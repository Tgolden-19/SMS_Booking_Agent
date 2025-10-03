from fastapi import FastAPI, Request, Form, status, Response
from fastapi.responses import PlainTextResponse
from twilio.twiml.messaging_response import MessagingResponse
import chatdriver as chat
import databasemngr as db
import twiliointgr as twil
import courseinfo as courses
import geocoding as geo
import datetime
from time import sleep
import os
import asyncio
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("uvicorn.error")
DEBUG= bool(os.getenv("APP_DEBUG"))
app = FastAPI()

@app.on_event("startup")
async def startup():
    """The function to manage and run all full stack webapp setup functions. 
    Default is set as only setting up Database"""
    db.check_db()

@app.on_event("shutdown")
async def shutdown():
    """The function that manages the shutdown of the server. We want all spawned
      async functions to resolve before closing the server so it just closes the
        main thread right now."""
    print("Shutting down service...")

@app.post("/msg")
async def sms_webhook(request: Request):
    """This is the call for the webhook from twilio where the message gets handled 
    and sent to various functions to be processed then returns a message as of 
    right now it returns a message for every incoming one but there is a plan to
     initialize a cooldown that waits for any new messages over 3 seconds and if
     a new one comes in then delete this message thread and only process the most
     recent one"""
    if DEBUG:
        logger.info("got a message!")
        print("got a message!")
    # print("test print did it run?")
    form_data = await request.form()
    From = form_data.get("From")
    Body = form_data.get("Body")
    phone_number = From.strip()
    twil_number = form_data.get("To")
    message = Body.strip()
    reply = "Error"
    new = False
    booking_msg = None
    twilio_response = MessagingResponse()

    if DEBUG:
        logger.info(message)
        print(message)
    
        # print("starting cooldown to wait for new messages...")
    await asyncio.sleep(3) #sleep cooldown to wait for new messages 
    # print("wait over...")
    twil.message_checkin(message, phone_number, twil_number)
    chat_history = twil.get_chat_history(phone_number, twil_number)
    if not twil.is_latest_msg(message, chat_history): #checks updated chat history
        if DEBUG:
            # print("message: " + message)
            # print("twilio last message: " + str(chat_history[-1]))
            # print("this is not the most recent message in the chat history therefore skipping this message")
            logger.info("message: " + message)
            logger.info("twilio last message: " + str(chat_history[-1]["content"]))
            logger.info("this is not the most recent message in the chat history therefore skipping this message")
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    # chat_history = twil.get_chat_history(phone_number, twil_number)

    chat_history = twil.remove_until_prev_booking(chat_history)
    chat_history = twil.start_again_chat(chat_history)

    if db.user_get_info(phone_number) == None:
        if DEBUG:
            print("is a new user")
        user_info = chat.extract_user_info(chat_history)
        new = True

        if user_info != None:
            if DEBUG:
                print("adding new user")
            try:
                geo.addr_to_coords(user_info.address)
                await asyncio.sleep(1)
            except:
                twilio_response.message("Sorry, that address didn't come up in any registry we use. Is it possible you entered it incorrectly?")
                return Response(content=str(twilio_response), media_type="application/xml", status_code=200)
            db.add_user(user_info.name, phone_number, user_info.address)
    else:
        booking_info = chat.extract_booking_info(chat_history)
        if DEBUG:
            # print("user is currently booking a round of golf!")
            # print("booking info: ")
            # print(booking_info)
            logger.info("user is currently booking a round of golf!")
            logger.info("booking info: ")
            logger.info(booking_info)
        if booking_info != None:
            if DEBUG:
                # print("got a valid booking!")
                logger.info("got a valid booking!")
            new = False
            user = db.user_get_info(phone_number)
            address = user["address"]
            lat, lon = geo.addr_to_coords(address)
            if DEBUG:
                logger.info("checking courses near: " + address)
                logger.info(f"the coords for the address are {lat}, {lon}")
            book_date = datetime.datetime.now()
            if not booking_info.datetime == 'now':
                book_date = datetime.datetime.strptime(booking_info.datetime, "%Y-%m-%d %H:%M:%S.%f")
            book_time_ref = courses.convert_time(book_date.hour, book_date.minute)
            mintime = book_time_ref
            maxtime = book_time_ref+6
            if not booking_info.datetime == 'now':
                mintime = book_time_ref-3
                maxtime = book_time_ref+3
            max_price = 1000
            if not booking_info.max_price == -1:
                max_price = booking_info.max_price
            clubs = courses.get_courses(book_date, lon, lat, players=booking_info.num_players, min_time=mintime, max_time=maxtime, price_max=max_price)
            if len(clubs) == 0:
                twilio_response.message("We couldn't find any bookings for that time. We're sorry for the inconvenience. It's possible that there are no more bookings available for that time or you could try to book again closer to that date.")
                return Response(content=str(twilio_response), media_type="application/xml", status_code=200)
            if DEBUG:
                if clubs == None:
                    logger.info("failed to grab any courses")
            top_choices = courses.top_3_links(clubs)
            clubs_formatted = courses.msg_format_courses(top_choices, book_date, mintime, maxtime)
            booking_msg = chat.booking_response(clubs_formatted)
            if DEBUG:
                if booking_msg == None:
                    logger.info("failed genrating booking msg!")
                else:
                    logger.info("message with all courses is: " + booking_msg)
    

    if booking_msg != None:
        twilio_response.message(booking_msg)
        return Response(content=str(twilio_response), media_type="application/xml", status_code=200)
        # await asyncio.sleep(1)


    chat_history = twil.get_chat_history(phone_number, twil_number)
    chat_history = twil.remove_until_prev_booking(chat_history)
    chat_history = twil.start_again_chat(chat_history)

    reply = chat.convo_cont(new, chat_history)
    if DEBUG:
        # print("sending user: " + reply)
        logger.info("sending user: " + reply)

    twilio_response.message(reply)

    # return Response(twilio_response, status_code=status.HTTP_200_OK) #old return that didn't work and I'm not sure why
    return Response(content=str(twilio_response), media_type="application/xml", status_code=200)

@app.post("/test")
async def test_endpoint(request: Request):
    """this was for testing the endpoint using a developers terminal and cURL
    int the future it may be used for direct webpage interactions"""
    messages_test = []
    body = await request.body()
    print("Recieved message:", body)
    if chat.is_new_user_test():
        user = chat.extract_user_info_test(body, messages_test)
        if user != None:
            chat.set_pn_test(user.phone_num)
            chat.set_name_test(user.name)
    else:
        booking = chat.extract_booking_info_test(body, messages_test)
        if booking != None:
            print("got a booking!")

    response = chat.convo_cont_test(chat.is_new_user_test(), messages_test)
    return Response(response,)


@app.get("/health")
async def health_check():
    print("Health check ping received!")
    return {"status": "ok"}

@app.post("/admin")
async def admin_endpoint():
    print("accessing admin features")