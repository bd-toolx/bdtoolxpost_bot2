import json
import os
import requests
import re
import base64
from datetime import datetime

BOT_TOKEN = "8650941200:AAGmp3pTrGtn-pSH4nGpw0bTG6fL5fxQWDY"
GPLINKS_API = "44f0abb70dcad7225128110dc8cf998018a32442"

def shorten_url(url):
    try:
        api_url = f"https://api.gplinks.com/api?api={GPLINKS_API}&url={url}&format=text"
        response = requests.get(api_url, timeout=10)
        if response.status_code == 200:
            return response.text.strip()
    except:
        pass
    return url

def extract_urls(text):
    url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
    return re.findall(url_pattern, text)

def get_posts():
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        return [], None
    url = "https://api.github.com/repos/bdtoolxmedia/bdtoolxpost_bot/contents/posts.json"
    headers = {"Authorization": f"token {token}"}
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            content = base64.b64decode(data["content"]).decode("utf-8")
            return json.loads(content), data["sha"]
    except:
        pass
    return [], None

def save_posts(posts, sha):
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        return False
    url = "https://api.github.com/repos/bdtoolxmedia/bdtoolxpost_bot/contents/posts.json"
    headers = {"Authorization": f"token {token}", "Content-Type": "application/json"}
    content = base64.b64encode(json.dumps(posts, ensure_ascii=False, indent=2).encode()).decode()
    payload = {"message": f"New post - {datetime.now().strftime('%Y-%m-%d %H:%M')}", "content": content, "sha": sha}
    try:
        response = requests.put(url, headers=headers, json=payload, timeout=15)
        return response.status_code == 200
    except:
        return False

def send_message(chat_id, text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=10)
    except:
        pass

def process_message(message):
    chat_id = message.get("chat", {}).get("id")
    text = message.get("text") or message.get("caption", "")
    if not text or not chat_id:
        return
    urls = extract_urls(text)
    processed_text = text
    short_urls = []
    for url in urls:
        short = shorten_url(url)
        processed_text = processed_text.replace(url, short)
        short_urls.append({"original": url, "short": short})
    post = {
        "id": int(datetime.now().timestamp()),
        "text": processed_text,
        "original_text": text,
        "short_urls": short_urls,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "timestamp": int(datetime.now().timestamp()),
        "chat_id": str(chat_id)
    }
    posts, sha = get_posts()
    if sha:
        posts.insert(0, post)
        posts = posts[:100]
        if save_posts(posts, sha):
            reply = f"✅ পোস্ট সফল!\n\n🔗 Short URLs:\n" + "\n".join([u["short"] for u in short_urls[:3]])
            send_message(chat_id, reply)
        else:
            send_message(chat_id, "❌ পোস্ট সেভ করতে সমস্যা!")
    else:
        send_message(chat_id, "❌ GitHub টোকেন সেট করুন!")

def handler(event, context):
    if event.get('httpMethod') == 'GET':
        if event.get('queryStringParameters', {}).get('set'):
            host = event.get('headers', {}).get('host', '')
            webhook_url = f"https://{host}/.netlify/functions/bot"
            telegram_url = f"https://api.telegram.org/bot{BOT_TOKEN}/setWebhook?url={webhook_url}"
            response = requests.get(telegram_url, timeout=10)
            return {'statusCode': 200, 'body': json.dumps({'message': 'Webhook set!', 'response': response.json()})}
        return {'statusCode': 200, 'body': json.dumps({'message': 'BD ToolX Bot is running! Visit /?set=1 to set webhook'})}
    if event.get('httpMethod') == 'POST':
        try:
            body = json.loads(event.get('body', '{}'))
            message = body.get('message') or body.get('channel_post')
            if message:
                process_message(message)
            return {'statusCode': 200, 'body': 'OK'}
        except Exception as e:
            return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}
    return {'statusCode': 405, 'body': 'Method Not Allowed'}