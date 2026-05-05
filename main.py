import smtplib
import ssl
import time
import random
import threading
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict
import socket
import colorama
from colorama import Fore, Style
import os
import sys
from collections import deque
import json
import requests
from datetime import datetime, timedelta
import telebot
from telebot import types

colorama.init(autoreset=True)

BOT_TOKEN = "8763413992:AAGHLdEkzr1d4F-JokJuuojP4B1SDwKTu7U"
ADMIN_CHAT_ID = "8530130542"
WELCOME_IMAGE = "https://i.ibb.co.com/fdQTLJDb/file-00000000a1e87209b0702f32a65e3d7d.png"

PREMIUM_FILE = "premium_users.json"
LOG_FILE = "report_log.txt"

GMAIL_USER = "hozooproject@gmail.com"
GMAIL_PASS = "meld gysg qtcs opwq"

RECIPIENTS = [
    "abuse@google.com",
    "legal@support.youtube.com",
    "copyright@youtube.com",
    "support@youtube.com",
    "policy@youtube.com",
    "trustandsafety@google.com",
    "report@youtube.com"
]

SMTP_SERVERS = [
    {"host": "smtp.gmail.com", "port": 587, "weight": 10},
    {"host": "smtp.gmail.com", "port": 465, "weight": 10},
    {"host": "smtp-relay.gmail.com", "port": 587, "weight": 8},
    {"host": "smtp-relay.gmail.com", "port": 465, "weight": 8},
    {"host": "aspmx.l.google.com", "port": 25, "weight": 5},
    {"host": "alt1.aspmx.l.google.com", "port": 25, "weight": 5},
    {"host": "alt2.aspmx.l.google.com", "port": 25, "weight": 5},
    {"host": "alt3.aspmx.l.google.com", "port": 25, "weight": 5},
    {"host": "alt4.aspmx.l.google.com", "port": 25, "weight": 5},
    {"host": "smtp2.gmail.com", "port": 587, "weight": 7},
    {"host": "smtp2.gmail.com", "port": 465, "weight": 7},
    {"host": "smtp3.gmail.com", "port": 587, "weight": 7},
    {"host": "smtp3.gmail.com", "port": 465, "weight": 7},
    {"host": "smtp4.gmail.com", "port": 587, "weight": 7},
    {"host": "smtp4.gmail.com", "port": 465, "weight": 7},
    {"host": "smtp5.gmail.com", "port": 587, "weight": 6},
    {"host": "smtp5.gmail.com", "port": 465, "weight": 6},
    {"host": "smtp6.gmail.com", "port": 587, "weight": 6},
    {"host": "smtp6.gmail.com", "port": 465, "weight": 6},
]

COUNTER_SUCCESS = 0
COUNTER_FAIL = 0
COUNTER_LOCK = threading.Lock()
FAILED_TASKS = deque()
SERVER_COOLDOWN = {}
COOLDOWN_LOCK = threading.Lock()
STOP_FLAG = threading.Event()

LINK_TO_REPORT = ""
VIDEO_LINK = ""
TOTAL_EMAILS = 200
MAX_RETRIES = 10
THREADS = 20
BATCH_SIZE = 10
BATCH_DELAY = 3
SMTP_TIMEOUT = 45

bot = telebot.TeleBot(BOT_TOKEN, parse_mode='HTML')

def load_premium_users():
    try:
        with open(PREMIUM_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_premium_users(data):
    with open(PREMIUM_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def is_premium(chat_id):
    premium_data = load_premium_users()
    user_id = str(chat_id)
    
    if user_id not in premium_data:
        return False
    
    expiry = datetime.fromisoformat(premium_data[user_id]['expiry'])
    if datetime.now() > expiry:
        return False
    
    return True

def get_premium_expiry(chat_id):
    premium_data = load_premium_users()
    user_id = str(chat_id)
    if user_id in premium_data:
        return datetime.fromisoformat(premium_data[user_id]['expiry'])
    return None

def get_premium_days_left(chat_id):
    expiry = get_premium_expiry(chat_id)
    if expiry:
        delta = expiry - datetime.now()
        return max(0, delta.days)
    return 0

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def log_success(msg):
    timestamp = time.strftime("%H:%M:%S")
    text = f"[{timestamp}] ✓ {msg}"
    print(f"{Fore.GREEN}{text}{Style.RESET_ALL}")
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(text + '\n')

def log_fail(msg):
    timestamp = time.strftime("%H:%M:%S")
    text = f"[{timestamp}] ✗ {msg}"
    print(f"{Fore.RED}{text}{Style.RESET_ALL}")
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(text + '\n')

def log_info(msg):
    timestamp = time.strftime("%H:%M:%S")
    text = f"[{timestamp}] → {msg}"
    print(f"{Fore.CYAN}{text}{Style.RESET_ALL}")
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(text + '\n')

def log_warning(msg):
    timestamp = time.strftime("%H:%M:%S")
    text = f"[{timestamp}] ⚠ {msg}"
    print(f"{Fore.YELLOW}{text}{Style.RESET_ALL}")
    with open(LOG_FILE, 'a', encoding='utf-8') as f:
        f.write(text + '\n')

def log_banner():
    banner = f"""
{Fore.RED}██╗  ██╗ ██████╗ ███████╗ ██████╗  ██████╗     ███╗   ███╗██████╗ 
{Fore.RED}██║  ██║██╔═══██╗╚══███╔╝██╔═══██╗██╔═══██╗    ████╗ ████║██╔══██╗
{Fore.RED}███████║██║   ██║  ███╔╝ ██║   ██║██║   ██║    ██╔████╔██║██║  ██║
{Fore.RED}██╔══██║██║   ██║ ███╔╝  ██║   ██║██║   ██║    ██║╚██╔╝██║██║  ██║
{Fore.RED}██║  ██║╚██████╔╝███████╗╚██████╔╝╚██████╔╝    ██║ ╚═╝ ██║██████╔╝
{Fore.RED}╚═╝  ╚═╝ ╚═════╝ ╚══════╝ ╚═════╝  ╚═════╝     ╚═╝     ╚═╝╚═════╝ 
{Fore.YELLOW}              YOUTUBE REPORT BOT TELEGRAM v5.0
{Fore.YELLOW}              Bot: @YoutubeReportBot
{Fore.YELLOW}              Mode: TELEGRAM INTEGRATED
{Style.RESET_ALL}
"""
    print(banner)

def generate_random_email() -> str:
    first_names = [
        "john", "jane", "alex", "mike", "sarah", "david", "emma", "chris", "lisa", "kevin",
        "anna", "ryan", "jessica", "daniel", "sophie", "matthew", "olivia", "james", "emily", "brian",
        "nathan", "chloe", "andrew", "isabella", "joshua", "mia", "brandon", "ava", "justin", "grace",
        "tyler", "lily", "samuel", "zoe", "benjamin", "hannah", "dylan", "ella", "connor", "scarlett",
        "cameron", "victoria", "logan", "samantha", "jordan", "natalie", "carlos", "lauren", "ian", "haley",
        "ethan", "madison", "aiden", "aubrey", "jackson", "riley", "lucas", "aria", "mason", "layla"
    ]
    last_names = [
        "smith", "johnson", "brown", "williams", "jones", "miller", "davis", "garcia", "rodriguez", "wilson",
        "martinez", "anderson", "taylor", "thomas", "moore", "jackson", "martin", "lee", "perez", "thompson",
        "white", "harris", "sanchez", "clark", "ramirez", "lewis", "robinson", "walker", "young", "allen"
    ]
    
    patterns = [
        lambda: f"{random.choice(first_names)}{random.choice(last_names)}{random.randint(1, 99999)}@gmail.com",
        lambda: f"{random.choice(first_names)}.{random.choice(last_names)}{random.randint(100, 9999)}@gmail.com",
        lambda: f"{random.choice(first_names)}_{random.choice(last_names)}{random.randint(1, 999)}@gmail.com",
        lambda: f"{random.choice(first_names)}{random.randint(1000, 9999)}@gmail.com",
    ]
    
    return random.choice(patterns)()

def generate_message_id() -> str:
    domains = ["gmail.com", "google.com", "youtube.com", "googlemail.com", "googlegroups.com"]
    rand_id = ''.join(random.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=random.randint(32, 56)))
    return f"<{rand_id}@{random.choice(domains)}>"

def create_email_body(link_report: str, video_link: str) -> str:
    templates = [
        f"""Dear YouTube Team,

I would like to report a YouTube channel that appears to be violating YouTube Community Guidelines.

Channel URL: {link_report}
Evidence Video: {video_link}

Reason for report: The channel is posting spam, misleading content, and potentially engaging in scam activities. This violates YouTube's policies on spam, deceptive practices, and scams.

I urge your team to investigate and take appropriate enforcement action against this channel.

Thank you for protecting the YouTube community.

Sincerely,
Concerned User""",

        f"""To YouTube Trust & Safety,

URGENT: This channel requires immediate review for policy violations.

Channel: {link_report}
Content: {video_link}

Violations observed:
• Spam and deceptive content
• Scam operations targeting users
• Misleading thumbnails and metadata
• Coordinated inauthentic behavior

Please escalate this report to your content moderation team for swift action.

Best regards,
Dedicated User""",

        f"""Hello YouTube Review Team,

Formal complaint against channel violating YouTube Community Guidelines.

Reported Channel: {link_report}
Supporting Evidence: {video_link}

This channel consistently posts content that violates YouTube's spam and deceptive practices policies.

I request a complete investigation and removal of this channel if violations are confirmed.

Respectfully,
Concerned Community Member""",

        f"""Dear Google Abuse Department,

I am reporting a YouTube channel that is actively violating platform policies.

Channel URL: {link_report}
Video Evidence: {video_link}

Nature of abuse:
- Spam content distribution
- Scam and fraudulent activities
- Misleading user experience

Please take immediate enforcement measures against this channel.

Thank you,
Vigilant User""",

        f"""ATTN: YouTube Policy Enforcement

This channel is in clear violation of multiple YouTube policies.

Channel: {link_report}
Video: {video_link}

Policy sections violated:
- Spam, deceptive practices & scams policies
- Community Guidelines on misleading content
- Terms of Service on harmful content

The channel requires immediate suspension pending full review.

Regards,
Active YouTube Community Member"""
    ]
    
    return random.choice(templates)

def create_mime_message(sender_email: str, recipient: str, subject: str, body: str) -> str:
    msg = MIMEMultipart('alternative')
    
    msg['From'] = f"User Report <{sender_email}>"
    msg['To'] = recipient
    msg['Subject'] = subject
    msg['Date'] = time.strftime("%a, %d %b %Y %H:%M:%S +0000", time.gmtime())
    msg['Message-ID'] = generate_message_id()
    msg['MIME-Version'] = '1.0'
    msg['User-Agent'] = random.choice([
        'Mozilla Thunderbird 102.0', 'Microsoft Outlook 16.0.15028',
        'Apple Mail (16.0)', 'Evolution 3.44.0', 'Spark Mail 3.0'
    ])
    msg['X-Mailer'] = random.choice([
        'Mozilla Thunderbird 102.0', 'Microsoft Outlook 16.0',
        'Apple Mail (16.0)', 'Evolution 3.44.0'
    ])
    msg['X-Priority'] = str(random.choice([1, 2, 3]))
    msg['Importance'] = random.choice(['high', 'normal', 'low'])
    msg['X-Originating-IP'] = f"{random.randint(10,223)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"
    
    msg.attach(MIMEText(body, 'plain', 'utf-8'))
    
    return msg.as_string()

def get_available_server() -> Dict:
    global SERVER_COOLDOWN
    
    current_time = time.time()
    
    with COOLDOWN_LOCK:
        available = []
        for server in SMTP_SERVERS:
            server_key = f"{server['host']}:{server['port']}"
            cooldown_until = SERVER_COOLDOWN.get(server_key, 0)
            
            if current_time >= cooldown_until:
                available.append(server)
        
        if not available:
            min_cooldown = min(SERVER_COOLDOWN.values()) if SERVER_COOLDOWN else current_time
            wait_time = max(0, min_cooldown - current_time + 1)
            if wait_time > 0:
                time.sleep(wait_time)
            available = list(SMTP_SERVERS)
    
    weights = [s['weight'] for s in available]
    return random.choices(available, weights=weights, k=1)[0]

def set_server_cooldown(server: Dict, cooldown_seconds: int):
    global SERVER_COOLDOWN
    
    server_key = f"{server['host']}:{server['port']}"
    with COOLDOWN_LOCK:
        SERVER_COOLDOWN[server_key] = time.time() + cooldown_seconds

def send_single_email(email_num: int, recipient: str, sender_email: str) -> bool:
    global COUNTER_SUCCESS, COUNTER_FAIL, FAILED_TASKS
    
    if STOP_FLAG.is_set():
        return False
    
    retry_count = 0
    base_delay = 1
    
    while retry_count < MAX_RETRIES:
        if STOP_FLAG.is_set():
            return False
            
        try:
            smtp_config = get_available_server()
            host = smtp_config['host']
            port = smtp_config['port']
            
            subject_variations = [
                f"Report: Spam/Scam Content – Channel {LINK_TO_REPORT}",
                f"Urgent Report: Policy Violation - YouTube Channel",
                f"Community Guidelines Violation Report - {LINK_TO_REPORT}",
                f"Spam Report: YouTube Channel Violation #{email_num}",
                f"YouTube Policy Violation - Immediate Review Required",
                f"Report: Deceptive Content on YouTube - {LINK_TO_REPORT}",
                f"User Report: Scam Channel on YouTube",
                f"Violation Report: YouTube Community Guidelines",
                f"Security Report: Suspicious YouTube Activity",
                f"Content Violation Alert - YouTube Platform",
            ]
            
            subject = random.choice(subject_variations)
            body = create_email_body(LINK_TO_REPORT, VIDEO_LINK)
            msg_string = create_mime_message(sender_email, recipient, subject, body)
            
            time.sleep(random.uniform(0.3, 1.5))
            
            if port == 465:
                context = ssl.create_default_context()
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                context.minimum_version = ssl.TLSVersion.TLSv1_2
                
                with smtplib.SMTP_SSL(host, port, context=context, timeout=SMTP_TIMEOUT) as server:
                    server.ehlo()
                    time.sleep(random.uniform(0.1, 0.3))
                    server.login(GMAIL_USER, GMAIL_PASS)
                    time.sleep(random.uniform(0.1, 0.3))
                    server.sendmail(sender_email, recipient, msg_string)
                    time.sleep(random.uniform(0.1, 0.2))
                    server.quit()
            else:
                context = ssl.create_default_context()
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                
                with smtplib.SMTP(host, port, timeout=SMTP_TIMEOUT) as server:
                    server.ehlo()
                    time.sleep(random.uniform(0.1, 0.3))
                    server.starttls(context=context)
                    server.ehlo()
                    time.sleep(random.uniform(0.1, 0.3))
                    server.login(GMAIL_USER, GMAIL_PASS)
                    time.sleep(random.uniform(0.1, 0.3))
                    server.sendmail(sender_email, recipient, msg_string)
                    time.sleep(random.uniform(0.1, 0.2))
                    server.quit()
            
            with COUNTER_LOCK:
                COUNTER_SUCCESS += 1
            
            set_server_cooldown(smtp_config, random.randint(2, 8))
            
            log_success(f"#{email_num} → {recipient} | {host}:{port} | From: {sender_email[:30]}...")
            return True
            
        except smtplib.SMTPServerDisconnected:
            set_server_cooldown(smtp_config, random.randint(15, 30))
            retry_count += 1
            time.sleep(base_delay * (retry_count + 1))
        except smtplib.SMTPAuthenticationError:
            set_server_cooldown(smtp_config, random.randint(30, 60))
            retry_count += 1
            time.sleep(base_delay * (retry_count + 2))
        except smtplib.SMTPRecipientsRefused:
            with COUNTER_LOCK:
                COUNTER_FAIL += 1
            log_fail(f"#{email_num} Recipient refused → {recipient}")
            return False
        except smtplib.SMTPDataError:
            set_server_cooldown(smtp_config, random.randint(10, 25))
            retry_count += 1
            time.sleep(base_delay * (retry_count + 1))
        except smtplib.SMTPConnectError:
            set_server_cooldown(smtp_config, random.randint(20, 40))
            retry_count += 1
            time.sleep(base_delay * (retry_count + 2))
        except (socket.gaierror, socket.timeout, ssl.SSLError, ConnectionRefusedError, ConnectionResetError, OSError):
            retry_count += 1
            time.sleep(base_delay * (retry_count + 1))
        except Exception:
            retry_count += 1
            time.sleep(base_delay * (retry_count + 1))
    
    with COUNTER_LOCK:
        COUNTER_FAIL += 1
        FAILED_TASKS.append((email_num, recipient, sender_email))
    
    log_fail(f"#{email_num} GAGAL total {MAX_RETRIES}x retry → {recipient}")
    return False

def generate_bulk_senders(count: int) -> List[str]:
    return [generate_random_email() for _ in range(count)]

def check_dns() -> bool:
    hosts = ['smtp.gmail.com', 'gmail.com', 'google.com']
    for host in hosts:
        try:
            socket.gethostbyname(host)
            return True
        except socket.gaierror:
            continue
    return False

def process_failed_tasks():
    global FAILED_TASKS, COUNTER_FAIL, COUNTER_SUCCESS
    
    while FAILED_TASKS and not STOP_FLAG.is_set():
        task = FAILED_TASKS.popleft()
        email_num, recipient, sender = task
        
        log_warning(f"Retry failed task #{email_num} → {recipient}")
        
        time.sleep(random.uniform(5, 10))
        
        success = send_single_email(email_num, recipient, generate_random_email())
        
        if success:
            with COUNTER_LOCK:
                COUNTER_FAIL -= 1

def run_report_engine(link_report, video_link, total_emails, chat_id):
    global LINK_TO_REPORT, VIDEO_LINK, TOTAL_EMAILS, COUNTER_SUCCESS, COUNTER_FAIL, STOP_FLAG
    
    LINK_TO_REPORT = link_report
    VIDEO_LINK = video_link
    TOTAL_EMAILS = total_emails
    COUNTER_SUCCESS = 0
    COUNTER_FAIL = 0
    STOP_FLAG.clear()
    
    log_info(f"Report dimulai oleh Chat ID: {chat_id}")
    log_info(f"Target Channel: {LINK_TO_REPORT}")
    log_info(f"Target Video: {VIDEO_LINK}")
    log_info(f"Total Email: {TOTAL_EMAILS}")
    
    bot.send_message(chat_id, f"""
<b>🚀 YOUTUBE REPORT STARTED</b>

<b>Target Channel:</b> {LINK_TO_REPORT}
<b>Target Video:</b> {VIDEO_LINK}
<b>Total Email:</b> {TOTAL_EMAILS}
<b>Threads:</b> {THREADS}

<i>Proses report berjalan...</i>
""")
    
    sender_list = generate_bulk_senders(TOTAL_EMAILS)
    
    tasks = []
    for i in range(TOTAL_EMAILS):
        recipient = random.choice(RECIPIENTS)
        sender = sender_list[i]
        tasks.append((i + 1, recipient, sender))
    
    start_time = time.time()
    last_update_time = time.time()
    update_interval = 15
    
    try:
        with ThreadPoolExecutor(max_workers=THREADS) as executor:
            for batch_start in range(0, len(tasks), BATCH_SIZE):
                if STOP_FLAG.is_set():
                    break
                    
                batch_end = min(batch_start + BATCH_SIZE, len(tasks))
                batch = tasks[batch_start:batch_end]
                
                batch_futures = {
                    executor.submit(send_single_email, task[0], task[1], task[2]): task
                    for task in batch
                }
                
                for future in as_completed(batch_futures):
                    if STOP_FLAG.is_set():
                        break
                    try:
                        future.result(timeout=60)
                    except:
                        pass
                    
                    if time.time() - last_update_time > update_interval:
                        with COUNTER_LOCK:
                            succ = COUNTER_SUCCESS
                            fail = COUNTER_FAIL
                        
                        elapsed = time.time() - start_time
                        rate_per_min = succ / (elapsed / 60) if elapsed > 0 else 0
                        
                        try:
                            bot.send_message(chat_id, f"""
<b>📊 LIVE STATUS</b>

✅ <b>Sukses:</b> {succ}/{TOTAL_EMAILS}
❌ <b>Gagal:</b> {fail}
⏱ <b>Waktu:</b> {elapsed:.0f}s
🚀 <b>Rate:</b> {rate_per_min:.1f}/menit
📈 <b>Progress:</b> {(succ/TOTAL_EMAILS)*100:.1f}%
""")
                        except:
                            pass
                        
                        last_update_time = time.time()
                
                with COUNTER_LOCK:
                    current_success = COUNTER_SUCCESS
                
                if current_success >= TOTAL_EMAILS:
                    STOP_FLAG.set()
                    break
                
                if batch_end < len(tasks):
                    delay = BATCH_DELAY + random.uniform(1, 5)
                    time.sleep(delay)
            
            if not STOP_FLAG.is_set():
                while FAILED_TASKS and not STOP_FLAG.is_set():
                    with COUNTER_LOCK:
                        if COUNTER_SUCCESS >= TOTAL_EMAILS:
                            STOP_FLAG.set()
                            break
                    
                    process_failed_tasks()
                    time.sleep(random.uniform(3, 7))
                    
    except KeyboardInterrupt:
        STOP_FLAG.set()
    
    STOP_FLAG.set()
    elapsed = time.time() - start_time
    
    final_msg = f"""
<b>✅ REPORT SELESAI</b>

<b>Target:</b> {LINK_TO_REPORT}
<b>Berhasil:</b> {COUNTER_SUCCESS}
<b>Gagal:</b> {COUNTER_FAIL}
<b>Total Target:</b> {TOTAL_EMAILS}
<b>Waktu:</b> {elapsed:.0f} detik
<b>Success Rate:</b> {(COUNTER_SUCCESS/TOTAL_EMAILS)*100:.1f}%

<i>HOZOO MD - Report System</i>
"""
    
    bot.send_message(chat_id, final_msg)
    log_info(f"Report selesai untuk Chat ID: {chat_id}")

def is_admin(chat_id):
    return str(chat_id) == str(ADMIN_CHAT_ID)

@bot.message_handler(commands=['start'])
def cmd_start(message):
    chat_id = message.chat.id
    
    caption = """
<b>🔥 WELCOME TO YOUTUBE BANNED 🔥</b>

Bot Report YouTube Premium

<b>Commands:</b>
/report - Mulai report channel
/status - Cek status premium
/addprem - [ADMIN] Tambah premium
/delprem - [ADMIN] Hapus premium
/listprem - [ADMIN] List premium
/help - Bantuan

<i>HOZOO MD System</i>
"""
    
    try:
        bot.send_photo(chat_id, WELCOME_IMAGE, caption=caption)
    except:
        bot.send_message(chat_id, caption)

@bot.message_handler(commands=['help'])
def cmd_help(message):
    chat_id = message.chat.id
    
    help_text = """
<b>📖 BANTUAN YOUTUBE REPORT BOT</b>

<b>Commands User:</b>
/report <channel_url> <video_url> <jumlah>
  Contoh: /report https://youtube.com/@spammer https://youtube.com/watch?v=xxx 200

/status - Cek status premium & sisa hari

<b>Commands Admin:</b>
/addprem <chat_id> <hari>
  Contoh: /addprem 123456789 30

/delprem <chat_id>
  Contoh: /delprem 123456789

/listprem - List semua user premium

<b>Note:</b>
- User premium wajib buat akses report
- Maksimal 500 email per report
- Report diproses dengan multiple server

<i>HOZOO MD System</i>
"""
    
    bot.send_message(chat_id, help_text)

@bot.message_handler(commands=['status'])
def cmd_status(message):
    chat_id = message.chat.id
    
    if is_premium(chat_id):
        days_left = get_premium_days_left(chat_id)
        expiry = get_premium_expiry(chat_id)
        bot.send_message(chat_id, f"""
<b>✅ STATUS PREMIUM AKTIF</b>

<b>Chat ID:</b> {chat_id}
<b>Sisa Hari:</b> {days_left} hari
<b>Expiry:</b> {expiry.strftime('%d-%m-%Y %H:%M:%S')}

<i>Enjoy your premium access!</i>
""")
    else:
        bot.send_message(chat_id, """
<b>❌ PREMIUM TIDAK AKTIF</b>

Kamu belum terdaftar sebagai user premium.

Hubungi admin buat aktivasi:
/addprem <chat_id> <hari>
""")

@bot.message_handler(commands=['addprem'])
def cmd_addprem(message):
    chat_id = message.chat.id
    
    if not is_admin(chat_id):
        bot.send_message(chat_id, "❌ <b>Akses ditolak!</b> Admin only.")
        return
    
    args = message.text.split()
    if len(args) < 3:
        bot.send_message(chat_id, "❌ <b>Format:</b> /addprem <chat_id> <hari>\nContoh: /addprem 123456789 30")
        return
    
    target_id = args[1]
    days = int(args[2])
    
    premium_data = load_premium_users()
    
    expiry = datetime.now() + timedelta(days=days)
    premium_data[target_id] = {
        'chat_id': target_id,
        'expiry': expiry.isoformat(),
        'added_by': str(chat_id),
        'added_date': datetime.now().isoformat()
    }
    
    save_premium_users(premium_data)
    
    bot.send_message(chat_id, f"""
<b>✅ PREMIUM DITAMBAHKAN</b>

<b>Chat ID:</b> {target_id}
<b>Durasi:</b> {days} hari
<b>Expiry:</b> {expiry.strftime('%d-%m-%Y %H:%M:%S')}
""")
    
    try:
        bot.send_message(int(target_id), f"""
<b>🎉 SELAMAT! PREMIUM AKTIF</b>

Kamu sekarang premium user!
<b>Durasi:</b> {days} hari
<b>Expiry:</b> {expiry.strftime('%d-%m-%Y %H:%M:%S')}

Gunakan /report buat mulai report channel.
""")
    except:
        bot.send_message(chat_id, "⚠️ Gagal kirim notifikasi ke user.")

@bot.message_handler(commands=['delprem'])
def cmd_delprem(message):
    chat_id = message.chat.id
    
    if not is_admin(chat_id):
        bot.send_message(chat_id, "❌ <b>Akses ditolak!</b> Admin only.")
        return
    
    args = message.text.split()
    if len(args) < 2:
        bot.send_message(chat_id, "❌ <b>Format:</b> /delprem <chat_id>\nContoh: /delprem 123456789")
        return
    
    target_id = args[1]
    premium_data = load_premium_users()
    
    if target_id in premium_data:
        del premium_data[target_id]
        save_premium_users(premium_data)
        bot.send_message(chat_id, f"✅ <b>Premium user {target_id} dihapus!</b>")
    else:
        bot.send_message(chat_id, f"❌ <b>Chat ID {target_id} tidak ditemukan!</b>")

@bot.message_handler(commands=['listprem'])
def cmd_listprem(message):
    chat_id = message.chat.id
    
    if not is_admin(chat_id):
        bot.send_message(chat_id, "❌ <b>Akses ditolak!</b> Admin only.")
        return
    
    premium_data = load_premium_users()
    
    if not premium_data:
        bot.send_message(chat_id, "📭 <b>Belum ada user premium.</b>")
        return
    
    text = "<b>📋 LIST PREMIUM USERS</b>\n\n"
    
    for uid, data in premium_data.items():
        expiry = datetime.fromisoformat(data['expiry'])
        days_left = max(0, (expiry - datetime.now()).days)
        status = "✅" if days_left > 0 else "❌"
        text += f"{status} <code>{uid}</code>\n"
        text += f"   Expiry: {expiry.strftime('%d-%m-%Y')}\n"
        text += f"   Sisa: {days_left} hari\n\n"
    
    bot.send_message(chat_id, text)

@bot.message_handler(commands=['report'])
def cmd_report(message):
    chat_id = message.chat.id
    
    if not is_premium(chat_id):
        days_left = get_premium_days_left(chat_id)
        bot.send_message(chat_id, f"""
<b>❌ AKSES DITOLAK!</b>

Kamu bukan premium user.
Hubungi admin buat aktivasi premium.

<b>Chat ID kamu:</b> <code>{chat_id}</code>
""")
        return
    
    args = message.text.split()
    if len(args) < 4:
        bot.send_message(chat_id, """
<b>❌ FORMAT SALAH!</b>

<b>Format:</b> /report <channel_url> <video_url> <jumlah>

<b>Contoh:</b>
/report https://youtube.com/@spammer https://youtube.com/watch?v=xxx 200

<b>Maksimal:</b> 500 email
""")
        return
    
    channel_url = args[1]
    video_url = args[2]
    try:
        total = int(args[3])
    except:
        bot.send_message(chat_id, "❌ Jumlah harus angka!")
        return
    
    if total > 500:
        total = 500
        bot.send_message(chat_id, "⚠️ Jumlah dibatasi maksimal 500.")
    
    if total < 10:
        bot.send_message(chat_id, "❌ Minimal 10 email!")
        return
    
    bot.send_message(chat_id, f"""
<b>🔍 KONFIRMASI REPORT</b>

<b>Channel:</b> {channel_url}
<b>Video:</b> {video_url}
<b>Jumlah:</b> {total} email

<i>Memulai report engine...</i>
""")
    
    report_thread = threading.Thread(target=run_report_engine, args=(channel_url, video_url, total, chat_id))
    report_thread.daemon = True
    report_thread.start()

def main():
    clear_screen()
    log_banner()
    
    log_info("Cek koneksi DNS & Internet...")
    if not check_dns():
        log_fail("DNS tidak resolve. Cek koneksi internet lo.")
        sys.exit(1)
    log_success("Koneksi OK - DNS resolved")
    
    log_info("Loading premium database...")
    premium_data = load_premium_users()
    log_success(f"Loaded {len(premium_data)} premium users")
    
    log_info("Bot Telegram starting...")
    log_info(f"Bot Token: {BOT_TOKEN[:20]}...")
    log_info(f"Admin Chat ID: {ADMIN_CHAT_ID}")
    
    print(f"\n{Fore.GREEN}{'='*60}")
    print(f"{Fore.YELLOW}  BOT TELEGRAM AKTIF - SIAP MENERIMA PERINTAH")
    print(f"{Fore.YELLOW}  /start - Mulai bot")
    print(f"{Fore.YELLOW}  /report - Report channel")
    print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}\n")
    
    try:
        bot.infinity_polling(timeout=60, long_polling_timeout=30)
    except KeyboardInterrupt:
        log_warning("Bot stopped by user")
    except Exception as e:
        log_fail(f"Bot error: {e}")
        time.sleep(10)
        main()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Force stop by user{Style.RESET_ALL}")
    except Exception as e:
        print(f"\n{Fore.RED}Fatal error: {e}{Style.RESET_ALL}")
