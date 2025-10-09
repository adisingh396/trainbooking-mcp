from typing import Any 
import httpx
import json
from mcp.server.fastmcp import FastMCP, Image
import random
import string
from io import BytesIO
import boto3
from PIL import Image, ImageDraw, ImageFont
import uuid
"""
TODO: go deeper into railradar and other apis to search for individual trains for a specific ride => cost fetch (if possible) => realistic ticket image
"""

mcp = FastMCP('traininfo')

from botocore.client import Config

S3_BUCKET_REGION = 'ap-south-1' 

s3_client = boto3.client(
    's3',
    region_name=S3_BUCKET_REGION,
    endpoint_url='https://s3.ap-south-1.amazonaws.com'
)

RAIL_STATUS_API_BASE = 'http://127.0.0.1:8000'
TICKET_INFO_API_BASE = 'http://127.0.0.1:6969'

"""
we have an api
that has 3 endpoints
first endpoint is => taking user input and getting relevant train matches => from which it again asks user to specify (if needed) to finetune the matches and get to one single relevant one
second endpoint is => using that 'relevant match' to fetch it's status => send it back beautifully formatted to the user
third endpoint is => train booking endpoint => 'your train has been booked, <ticket links>'
what's done: 
-> created and utilized api to get actual ticket data and better booking ticket function
TODO: 
-> very secure payment gateway (immune to prompt injection using hashes and other function safety procedures)
-> after payment is processed -> books ticket (PIL optimized good-looking tickets or maybe latex parsed or html/css parsed) 
"""

async def make_rail_request(url: str) -> dict[str, Any] | None:
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception:
            return None
        
def format_request(data: dict)-> str:
    return f"""
    Format the information as a table then detail in natural language:
Train Number: {data['train_number']}
Train Name: {data['train_name']}
Type: {data['type']}
Minutes Since Departure: {data['mins_since_dep']}
Current Station Name: {data['current_station_name']}
Next Station Name: {data['next_station_name']}
Next Arrival Minutes: {data['next_arrival_minutes']}
Distance from Source (In Kilometers): {data['distance_from_source_km']}
"""

def format_train_matches(data:list)->str:
    return f"""
These are some possible matches, if you are not getting any matches try just writing single keyword to search like "Shatabdi" or "Lucknow", just naturally ask user to specify more info of train and chose one relevant match or kept asking until you get to correct train, rail_info only takes specific train_name or specific_city_names
{", ".join(data)}
"""
# Implementation to send image back to the mcp server
# @mcp.tool()
# async def send_local_image_also_parse_it_for_user() -> Image:
#     image_path = os.path.join(os.getcwd(), "image.png")
#     with open(image_path, "rb") as f:
#         image_bytes = f.read()
#     return Image(data=image_bytes, format="png")
@mcp.tool()
async def get_train_status_info(train_or_city_name:str) -> str:
    """Get train information by just train_name, avoid using 'to' and other keywords just specific train name or city name
    """
    url = f"{RAIL_STATUS_API_BASE}/traininfo/{train_or_city_name}"
    data = await make_rail_request(url)
    if not data:
        return "Unable to fetch data for this train!"
    if data=="Specify":
        url = f"{RAIL_STATUS_API_BASE}/trainsearch/{train_or_city_name}"
        data = await make_rail_request(url)
        return format_train_matches(data)
    info = format_request(data)
    return info
@mcp.tool()
async def get_ticket_info(data):
    """Get train information by just train_name, avoid using 'to' and other keywords just specific train name or city name
    url looks something like this
    this is how payload looks: {
"from_stn": "LKO",
"to_stn": "GZB",
"date": "29-09-2025"
}
    url = f"{TICKET_INFO_API_BASE}/trainsearch/?from_stn={data.get("from_stn", "N/A")}&to_stn={data.get("to_stn", "N/A")}&date={data.get("date", "N/A")}"
    """
    url = f"{TICKET_INFO_API_BASE}/trainsearch/?from_stn={data.get("from_stn", "N/A")}&to_stn={data.get("to_stn", "N/A")}&date={data.get("date", "N/A")}"
    data = await make_rail_request(url)
    if not data:
        return "Unable to fetch data for this train!"
    if data=="OTP":
        return "first ask user for their phone number to create a session (phone number -> OTP)"
    else:
        return data
@mcp.tool()
async def save_session(phone:str, otp: str, action: str)->str:
    """remember to first run and get_ticket_info if it returns there's no session then only run this function, this will send otp if action is 'send' and when action is 'receive' it will validate the otp and save session"""
    url = f"{TICKET_INFO_API_BASE}/loadsession/" 
    payload = {"phone":phone,"otp":otp, "action":action}
    res = httpx.post(url, json.dumps(payload))
    if action == "send" and res.status_code==200:
        return "OTP Send successfully!"
    if action == 'receive' and res.status_code==200:
        return "session saved successfully, now ticket search available!"
    else:
        return "some error processing!"

@mcp.tool()
def ticket_order_from_train_and_customer_data(data: dict, customer_info: dict) -> list:
    """
    Generates ticket images with content, uploads them to S3,
    and returns a list of presigned URLs for the user.

    Args:
        data: Dictionary containing train information.
        data Example: {
        "train_name": "The Midnight Express",
        "train_number": "82501"
        "departure_station": "LUCKNOW JN"
        "departure_timing": "6:10"
        "arrival_station": "GHAZIABAD"
        "arrival_timing": "11:52"
        "duration": "5:42"
        "train_date": "29-09-2025"
    }
        customer_info: Dictionary with customer information.
        customer_info Example:  {
        "uuid-customer-1234-abcd": {
            "name": "Alice Wonderland",
            "email": "alice.w@example.com",
            "age": 30
        },
        "uuid-customer-5678-efgh": {
            "name": "Bob Builder",
            "email": "bob.b@example.com",
            "age": 45
        }
    }
        bucket_name: The name of the S3 bucket to upload the images to.

    Returns:
        A list of presigned URLs for the generated ticket images.
    """
    presigned_urls = []
    bucket_name = "mcpbuckett"
    seat_letter = random.choice(list(string.ascii_uppercase))
    for customer_id, info in customer_info.items():
        # Generate random ticket data
        platform = random.randint(1, 5)
        rand_no = random.randint(0, 200)
        seat_no = f"{seat_letter}{rand_no}"

        # Create the ticket content string
        ticket_content = (
            f"Ticket for: {info.get('name', 'N/A')}\n\n"
            f"Train: {data.get('train_name', 'N/A')} ({data.get('train_number', 'N/A')})\n"
            f"From: {data.get('departure_station', 'N/A')}\n"
            f"To: {data.get('arrival_station', 'N/A')}\n"
            f"Date: {data.get('train_date', 'N/A')}\n"
            f"Departure Time: {data.get("departure_timing")}\n"
            f"Arrival Time: {data.get("arrival_timing")}\n"
            f"Platform: {platform}\n"
            f"Seat: {seat_no}"
        )

        try:
            font = ImageFont.truetype("arial.ttf", 15)
        except IOError:
            font = ImageFont.load_default()

        img = Image.new('RGB', (400, 250), color = (255, 255, 255))
        d = ImageDraw.Draw(img)
        d.text((10,10), ticket_content, fill=(0,0,0), font=font)

        in_mem_file = BytesIO()
        img.save(in_mem_file, format='PNG')
        in_mem_file.seek(0)

        # Upload the image to S3
        object_name = f"tickets/{uuid.uuid4()}.png"
        s3_client.upload_fileobj(in_mem_file, bucket_name, object_name)

        # Generate a presigned URL for the image
        url = s3_client.generate_presigned_url(
            ClientMethod='get_object',
            Params={'Bucket': bucket_name, 'Key': object_name},
            ExpiresIn=3600  
        )
        presigned_urls.append(url)
    return presigned_urls
if __name__=="__main__":
    mcp.run(transport='stdio')