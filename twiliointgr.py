from twilio.rest import Client
import os
from dotenv import load_dotenv
from time import sleep
import asyncio
load_dotenv()
DEBUG = False
#twilio integration

account_sid = os.getenv("TWILIO_SID")
auth_token = os.getenv("TWILIO_AUTH")

client = Client(account_sid, auth_token)

def get_chat_history(user_number, twil_number, limit=30):
    """Get recent messages involving this user limited to (limit) number of 
    messages FROM TWILIO and reformats it into a dictionary"""
    # Get recent messages involving this user
    messages = client.messages.list(
        to=user_number,
        from_=twil_number,
        limit=limit
    ) + client.messages.list(
        to=twil_number,
        from_=user_number,
        limit=limit
    )

    # Sort by date
    messages = sorted(messages, key=lambda msg: msg.date_sent or msg.date_created)

    # Convert to ChatGPT format
    chat_history = []
    for msg in messages:
        role = "user" if msg.from_ == user_number else "assistant"
        chat_history.append({
            "role": role,
            "content": msg.body
        })
    if DEBUG:
       for msg in chat_history:
        print(msg["content"])

    return chat_history

async def message_checkin(message, user_num, twil_num):
    asyncio.sleep(10)
    history = get_chat_history(user_num, twil_num)
    response = "Sorry for the wait. We'll try to get back to you as soon as possible, and if you don't get a message you can report the issue to us @ ____ or you can text to try again."
    if is_latest_msg(message, history):
        send_txt_msg(user_num, response, twil_num)


def send_txt_msg(phone_num, message, inc_num):
  """sends a message back through the python native sdk of twilio"""
  message = client.messages.create(
      from_=inc_num,
      body=message,
        to=phone_num)

  if(DEBUG):
    print(message.sid)
  return


def is_latest_msg(message, chat_history):
    """checks if the current message is the latest message"""
    if not chat_history:
        return False
    
    latest_content = chat_history[-1]["content"]
    
    # Normalize both strings for comparison
    def normalize_string(s):
        if s is None:
            return ""
        # Strip whitespace and normalize line endings
        return str(s).strip().replace('\r\n', '\n').replace('\r', '\n')
    
    normalized_message = normalize_string(message)
    normalized_latest = normalize_string(latest_content)
    
    is_match = normalized_message == normalized_latest
    
    if DEBUG:
        if not is_match:
            print(f"Message mismatch detected:")
            print(f"Input message: '{normalized_message}' (len: {len(normalized_message)})")
            print(f"Latest content: '{normalized_latest}' (len: {len(normalized_latest)})")
            print(f"Input repr: {repr(normalized_message)}")
            print(f"Latest repr: {repr(normalized_latest)}")
            print("is not the latest message! DONT TEXT BACK")
        else:
            print("Messages match - this is the latest message")
    
    return is_match
    
def is_latest_cooldown(message, chat_history):
   """ DO NOT USE THIS IT DOESN'T MAKE SENSE TO USE IN THE LOGICAL SEQUENCE
   checks if the current message is the latest message after a cooldown to 
   better track flow of conversation as some people text multiple messages 
   and we dont want to respond to evey message immediatel"""
   sleep(3)
   return is_latest_msg(message, chat_history)

def remove_until_prev_booking(chat_history):
    last_index = None
    domain = "www.golfnow.com"
    for i, message in enumerate(chat_history):
        if domain in message.get("content", ""):
            last_index = i
    if last_index is not None:
        return chat_history[last_index + 1:]
    else:
        return chat_history

def start_again_chat(messages):
    # Find the last "start over" message
    last_start_over = -1
    for i, msg in enumerate(messages):
        if "start over" in msg.get('content', '').lower():
            last_start_over = i
    
    # Return messages after the last start over
    if last_start_over >= 0:
        return messages[last_start_over:]
    return messages

def add_msg_db(phone_num, message, date_time):
   """adds the message to the messages database"""
   pass

def get_msgs_db(phone_num, num_of_msgs):
   """gets the latest n(num_of_msgs) messages from the database of messages"""
   pass

def get_latest_msg(phone_num):
   """only gets latest msg from the messages database"""
   latest_msg= get_msgs_db(phone_num, 1)
   return latest_msg

def remove_old_db():
   """removes all old messages from the messages db for compliance if its required"""
   pass