import os
import json
import logging
import requests
import random
import string
import re
import asyncio
from datetime import datetime
from telegram import Update, KeyboardButton, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters, CallbackQueryHandler
from telegram.constants import ParseMode

# ==================== কনফিগারেশন ====================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "8965909104:AAGwOQ6OrizRl04Ol17OI8STxMi2OcCMGGY").strip()
API_BASE_URL = os.environ.get("API_BASE_URL", f"http://127.0.0.1:{os.environ.get('PORT', '5000')}").rstrip("/")
ADMIN_IDS = [7661729292]

def is_owner(user_id):
    try:
        return int(user_id) in ADMIN_IDS
    except (TypeError, ValueError):
        return False

# ==================== চ্যানেল ও গ্রুপ কনফিগারেশন ====================
REQUIRED_CHANNELS = []

REQUIRED_GROUPS = []

NOTIFICATION_GROUP_ID ="@shappno_codexx"
# ==================== ডেটাবেস ফাইল ====================
DATA_DIR = os.environ.get("DATA_DIR", "/app/data")
os.makedirs(DATA_DIR, exist_ok=True)
DATA_FILE = os.path.join(DATA_DIR, "user_data.json")

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

# ==================== লগিং ====================
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# ==================== ইউটিলিটি ফাংশন ====================
def get_user_data(user_id):
    data = load_data()
    return data.get(str(user_id))

def update_user_data(user_id, new_data):
    data = load_data()
    data[str(user_id)] = new_data
    save_data(data)

def get_display_name(user_data):
    if 'display_name' in user_data:
        return user_data['display_name']
    elif 'username' in user_data:
        return user_data['username']
    else:
        return 'User'

def escape_markdown(text):
    if not text:
        return text
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    return re.sub(r'([%s])' % re.escape(escape_chars), r'\\\1', str(text))

def safe_markdown_text(text):
    if not text:
        return ""
    escaped = escape_markdown(text)
    return escaped

def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


_SMALL_CAPS = dict(zip("abcdefghijklmnopqrstuvwxyz", "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ"))
def stylize_message(value):
    if not isinstance(value, str):
        return value
    # Protect URLs, Telegram handles, slash commands, Markdown code, and the requested literal words.
    protected = []
    pattern = re.compile(r"https?://[^\s]+|@[A-Za-z0-9_]+|/[A-Za-z0-9_]+|`[^`]*`|\b(?:Link|name)\b", re.I)
    def hold(match):
        protected.append(match.group(0))
        return f"\u0001{len(protected)-1}\u0002"
    value = pattern.sub(hold, value)
    def convert_word(match):
        word = match.group(0)
        return word[0].upper() + ''.join(_SMALL_CAPS.get(ch, ch) for ch in word[1:].lower())
    value = re.sub(r"[A-Za-z]+", convert_word, value)
    for i, item in enumerate(protected):
        value = value.replace(f"\u0001{i}\u0002", item)
    return value


def normalize_stylized(value):
    if not isinstance(value, str):
        return value
    reverse = {v: k for k, v in _SMALL_CAPS.items()}
    reverse.update({
        "ᴀ":"a", "ʙ":"b", "ᴄ":"c", "ᴅ":"d", "ᴇ":"e", "ꜰ":"f",
        "ɢ":"g", "ʜ":"h", "ɪ":"i", "ᴊ":"j", "ᴋ":"k", "ʟ":"l",
        "ᴍ":"m", "ɴ":"n", "ᴏ":"o", "ᴘ":"p", "ǫ":"q", "ʀ":"r",
        "s":"s", "ᴛ":"t", "ᴜ":"u", "ᴠ":"v", "ᴡ":"w", "x":"x",
        "ʏ":"y", "ᴢ":"z"
    })
    return ''.join(reverse.get(ch, ch) for ch in value).strip()


def _install_message_styling():
    # Apply consistently to bot replies, notifications, edited messages, and button labels.
    from telegram import Message, Bot, CallbackQuery, KeyboardButton, InlineKeyboardButton
    for cls, method_name in ((Message, "reply_text"), (Bot, "send_message"), (CallbackQuery, "edit_message_text")):
        original = getattr(cls, method_name, None)
        if not original or getattr(original, "_shappno_styled", False):
            continue
        async def wrapped(self, *args, __original=original, **kwargs):
            args = list(args)
            if args and isinstance(args[0], str):
                args[0] = stylize_message(args[0])
            elif isinstance(kwargs.get("text"), str):
                kwargs["text"] = stylize_message(kwargs["text"])
            return await __original(self, *args, **kwargs)
        wrapped._shappno_styled = True
        setattr(cls, method_name, wrapped)
    for cls in (KeyboardButton, InlineKeyboardButton):
        original_init = cls.__init__
        if getattr(original_init, "_shappno_styled", False):
            continue
        def styled_init(self, *args, __original=original_init, **kwargs):
            args = list(args)
            if args and isinstance(args[0], str):
                args[0] = stylize_message(args[0])
            elif isinstance(kwargs.get("text"), str):
                kwargs["text"] = stylize_message(kwargs["text"])
            return __original(self, *args, **kwargs)
        styled_init._shappno_styled = True
        cls.__init__ = styled_init

_install_message_styling()

# ==================== গ্রুপ চেক ====================
def is_private_chat(update: Update):
    return update.effective_chat.type == "private"

# ==================== চেক ফাংশন ====================
async def check_user_joined_all(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    not_joined = []
    
    for channel in REQUIRED_CHANNELS:
        try:
            chat_member = await context.bot.get_chat_member(channel['id'], user_id)
            if chat_member.status in ['left', 'kicked']:
                not_joined.append(('channel', channel))
        except Exception as e:
            logger.error(f"Error checking channel {channel['id']}: {e}")
            not_joined.append(('channel', channel))
    
    for group in REQUIRED_GROUPS:
        try:
            chat_member = await context.bot.get_chat_member(group['id'], user_id)
            if chat_member.status in ['left', 'kicked']:
                not_joined.append(('group', group))
        except Exception as e:
            logger.error(f"Error checking group {group['id']}: {e}")
            not_joined.append(('group', group))
    
    return not_joined

def get_join_keyboard(not_joined, pending_ref=None):
    """জয়েন করার জন্য কীবোর্ড তৈরি - পেন্ডিং রেফারেল সহ"""
    keyboard = []
    
    for item_type, item in not_joined:
        if item_type == 'channel':
            keyboard.append([InlineKeyboardButton(
                f"📢 Join {item['name']}",
                url=f"https://t.me/{item['id'].replace('@', '')}"
            )])
        else:
            keyboard.append([InlineKeyboardButton(
                f"👥 Join {item['name']}",
                url=f"https://t.me/{item['id'].replace('@', '')}"
            )])
    
    # Verify বাটনে রেফারেল আইডি সংরক্ষণ
    if pending_ref:
        keyboard.append([InlineKeyboardButton(
            "✅ Verify & Claim Referral",
            callback_data=f"verify_ref_{pending_ref}"
        )])
    else:
        keyboard.append([InlineKeyboardButton("✅ Verify", callback_data="verify_membership")])
    
    return InlineKeyboardMarkup(keyboard)

# ==================== রেফারেল প্রসেসিং ফাংশন ====================
async def process_referral(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: str, ref_id: str):
    """রেফারেল প্রসেস করে - ইউজার ভেরিফাইড হওয়ার পর কল হবে"""
    logger.info(f"Processing referral: user={user_id}, referrer={ref_id}")
    
    # চেক 1: ইউজার নিজেকে রেফার করছে কিনা
    if ref_id == user_id:
        logger.info("Self referral blocked")
        return False
    
    # চেক 2: ইউজার আগে রেফারেল ব্যবহার করেছে কিনা
    user_data = get_user_data(user_id)
    if user_data.get('has_used_referral', False):
        logger.info("User already used referral")
        return False
    
    # চেক 3: রেফারার ইউজার আছে কিনা
    ref_user_data = get_user_data(ref_id)
    if not ref_user_data:
        logger.info(f"Referrer {ref_id} not found")
        return False
    
    # চেক 4: ইউজার ভেরিফাইড কিনা
    if not user_data.get('is_verified', False):
        logger.info("User not verified yet")
        return False
    
    # সব চেক পাস - রেফারেল প্রসেস
    logger.info("All checks passed, processing referral...")
    
    # রেফারার এর কাউন্ট বাড়ানো
    old_count = ref_user_data.get('referral_count', 0)
    ref_user_data['referral_count'] = old_count + 1
    update_user_data(ref_id, ref_user_data)
    logger.info(f"Added referral to {ref_id}. New count: {ref_user_data['referral_count']}")
    
    # ইউজারের ডেটা আপডেট করা
    user_data['referred_by'] = ref_id
    user_data['has_used_referral'] = True
    user_data['first_start'] = False
    user_data['pending_referral'] = None  # পেন্ডিং রেফারেল ক্লিয়ার
    update_user_data(user_id, user_data)
    logger.info(f"Updated user {user_id}: referred_by={ref_id}, has_used_referral=True")
    
    # রেফারার কে নোটিফিকেশন
    ref_display_name = get_display_name(ref_user_data)
    user_display_name = get_display_name(user_data)
    
    current_refs = ref_user_data.get('referral_count', 0)
    available_vps = current_refs // 5
    used_vps = ref_user_data.get('vps_created', 0)
    remaining = available_vps - used_vps
    
    notification = (
        f"🎉 *New Referral!*\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"👤 *{safe_markdown_text(user_display_name)}* has joined using your referral link!\n"
        f"📊 *Your Stats Updated:*\n"
        f"┌───────────────────\n"
        f"│ 🎯 Referrals: `{current_refs}`\n"
        f"│ 🎫 Available VPS: `{remaining}`\n"
        f"│ 🖥️ Used VPS: `{used_vps}`\n"
        f"└───────────────────\n"
        f"💪 Keep sharing your referral link to earn more VPS!"
    )
    
    try:
        await context.bot.send_message(
            chat_id=int(ref_id),
            text=notification,
            parse_mode=ParseMode.MARKDOWN
        )
        logger.info(f"Sent referral notification to {ref_id}")
    except Exception as e:
        logger.error(f"Failed to send notification to {ref_id}: {e}")
    
    return True

# ==================== স্টার্ট কমান্ড ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        bot_username = context.bot.username
        return
    
    user = update.effective_user
    user_id = str(user.id)
    
    context.user_data.pop('admin_set_target', None)
    context.user_data.pop('waiting_for_username', None)
    context.user_data.pop('waiting_for_password', None)
    context.user_data.pop('broadcast_message', None)
    context.user_data.pop('broadcast_preview', None)
    
    user_data = get_user_data(user_id)
    
    # পেন্ডিং রেফারেল চেক করা
    pending_ref = None
    args = context.args
    if args and args[0].startswith('SHAPPNO_'):
        pending_ref = args[0].split('_')[1]
        logger.info(f"Pending referral detected: {pending_ref} for user {user_id}")
    
    if not user_data:
        username = user.username if user.username else None
        display_name = user.first_name or str(user_id)
        if user.last_name:
            display_name += f" {user.last_name}"
            
        user_data = {
            'username': username,
            'display_name': display_name,
            'first_name': user.first_name or str(user_id),
            'referral_count': 0,
            'vps_created': 0,
            'server_list': [],
            'is_admin': int(user_id) in ADMIN_IDS,
            'referred_by': None,
            'has_used_referral': False,
            'first_start': True,
            'is_verified': False,
            'pending_referral': pending_ref
        }
        update_user_data(user_id, user_data)
        logger.info(f"New user created with pending_ref: {pending_ref}")
    else:
        # ইউজার আগে থেকেই আছে, পেন্ডিং রেফারেল সেট করুন
        if pending_ref and not user_data.get('has_used_referral', False):
            user_data['pending_referral'] = pending_ref
            update_user_data(user_id, user_data)
            logger.info(f"Pending referral set for existing user: {pending_ref}")
    
    not_joined = await check_user_joined_all(update, context)
    
    if not_joined:
        msg = (
            "🔒 *Verification Required*\n"
            "━━━━━━━━━━━━━━━━━━━━━\n\n"
            "⚠️ To use this bot, you must join:\n\n"
        )
        
        for item_type, item in not_joined:
            if item_type == 'channel':
                msg += f"📢 {item['name']}\n"
            else:
                msg += f"👥 {item['name']}\n"
        
        msg += "\n📌 *Please join all channels and groups then click Verify.*"
        
        pending = user_data.get('pending_referral')
        await update.message.reply_text(
            msg,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_join_keyboard(not_joined, pending)
        )
        return
    
    # সব জয়েন করেছে - এখন ভেরিফাই করুন
    if not user_data.get('is_verified', False):
        user_data['is_verified'] = True
        update_user_data(user_id, user_data)
        
        # পেন্ডিং রেফারেল চেক করুন (শুধুমাত্র যদি আগে ব্যবহার না করে থাকে)
        pending_ref = user_data.get('pending_referral')
        if pending_ref and not user_data.get('has_used_referral', False):
            logger.info(f"Processing pending referral for verified user: {pending_ref}")
            await process_referral(update, context, user_id, pending_ref)
            # process_referral এ already pending_referral ক্লিয়ার করা হবে
        
        await update.message.reply_text(
            "✅ *Verification Successful!*\n"
            "━━━━━━━━━━━━━━━━━━━━━\n\n"
            "🎉 You have joined all required channels and groups.\n"
            "Welcome to the bot!",
            parse_mode=ParseMode.MARKDOWN
        )
    
    display_name = get_display_name(user_data)
    safe_name = safe_markdown_text(display_name)
    
    available_vps = user_data.get('referral_count', 0) // 5
    used_vps = user_data.get('vps_created', 0)
    owner_user = is_owner(user_id)
    can_create = owner_user or available_vps > used_vps
    available_vps_label = "Unlimited" if owner_user else available_vps - used_vps
    
    dashboard = (
        f"👋 *Hello, {safe_name}!*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"╭─[ 📊 User Dashboard ]─╮\n"
        f"│ 👤 NAME: {safe_name}\n"
        f"│ 🆔 USER ID: `{user_id}`\n"
        f"│ 🔗 REFERRALS: {user_data.get('referral_count', 0)}\n"
        f"│ 🌐 VPS CREATED: {user_data.get('vps_created', 0)}\n"
        f"│ 🎫 AVAILABLE VPS: {available_vps_label}\n"
        f"│ ✅ VERIFIED: {'Yes' if user_data.get('is_verified', False) else 'No'}\n"
        f"╰─────────────────────╯\n\n"
    )
    
    if user_data.get('referred_by'):
        ref_by = user_data.get('referred_by')
        ref_data = get_user_data(ref_by)
        if ref_data:
            ref_name = get_display_name(ref_data)
            dashboard += f"🌟 *Referred by:* {safe_markdown_text(ref_name)}\n\n"
    
    if owner_user:
        dashboard += "👑 Owner access: Unlimited VPS creation."
    elif can_create:
        dashboard += "✅ *You can create a VPS now!*"
    else:
        needed = 5 - (user_data.get('referral_count', 0) % 5)
        if needed == 0:
            needed = 5
        dashboard += f"⏳ You need *{needed}* more referrals for the next VPS."

    await update.message.reply_text(
        dashboard, 
        reply_markup=get_main_keyboard(user_id), 
        parse_mode=ParseMode.MARKDOWN
    )

# ==================== ভেরিফাই Callback ====================
async def verify_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.message.chat.type != "private":
        await query.edit_message_text("❌ Please use this in private chat.")
        return
    
    user_id = str(query.from_user.id)
    user_data = get_user_data(user_id)
    
    if not user_data:
        await query.edit_message_text("❌ Please /start first.")
        return
    
    # ডেটা থেকে রেফারেল আইডি এক্সট্রাক্ট
    data = query.data
    pending_ref = None
    
    if data.startswith('verify_ref_'):
        pending_ref = data.replace('verify_ref_', '')
        logger.info(f"Verify with referral: {pending_ref}")
        
        # চেক করুন: ইউজার আগে রেফারেল ব্যবহার করেছে কিনা
        if user_data.get('has_used_referral', False):
            await query.edit_message_text(
                "❌ You have already used a referral link!\n"
                "You can only use one referral link.",
                parse_mode=ParseMode.MARKDOWN
            )
            return
        
        # চেক করুন: রেফারার ইউজার আছে কিনা
        if not get_user_data(pending_ref):
            await query.edit_message_text(
                "❌ Invalid referral link!",
                parse_mode=ParseMode.MARKDOWN
            )
            return
        
        # চেক করুন: নিজেকে রেফার করছে কিনা
        if pending_ref == user_id:
            await query.edit_message_text(
                "❌ You cannot refer yourself!",
                parse_mode=ParseMode.MARKDOWN
            )
            return
        
        user_data['pending_referral'] = pending_ref
        update_user_data(user_id, user_data)
    
    # রি-চেক করুন
    not_joined = await check_user_joined_all(update, context)
    
    if not_joined:
        msg = (
            "❌ *Verification Failed*\n"
            "━━━━━━━━━━━━━━━━━━━━━\n\n"
            "⚠️ You still haven't joined:\n\n"
        )
        
        for item_type, item in not_joined:
            if item_type == 'channel':
                msg += f"📢 {item['name']}\n"
            else:
                msg += f"👥 {item['name']}\n"
        
        msg += "\n📌 *Please join all and try again.*"
        
        pending = user_data.get('pending_referral')
        await query.edit_message_text(
            msg,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_join_keyboard(not_joined, pending)
        )
        return
    
    # সব জয়েন করেছে
    user_data['is_verified'] = True
    update_user_data(user_id, user_data)
    
    # পেন্ডিং রেফারেল প্রসেস করুন (শুধুমাত্র যদি আগে ব্যবহার না করে থাকে)
    pending_ref = user_data.get('pending_referral')
    referral_processed = False
    
    if pending_ref and not user_data.get('has_used_referral', False):
        logger.info(f"Processing pending referral on verify: {pending_ref}")
        referral_processed = await process_referral(update, context, user_id, pending_ref)
        # process_referral এ already pending_referral ক্লিয়ার করা হবে
    else:
        # যদি pending_ref থাকে কিন্তু has_used_referral true হয়, তাহলে pending ক্লিয়ার করুন
        if pending_ref and user_data.get('has_used_referral', False):
            user_data['pending_referral'] = None
            update_user_data(user_id, user_data)
            logger.info(f"Cleared pending referral for user {user_id} (already used)")
    
    # কনফার্মেশন মেসেজ
    if referral_processed:
        ref_data = get_user_data(pending_ref)
        ref_name = get_display_name(ref_data) if ref_data else "Unknown"
        await query.edit_message_text(
            f"✅ *Verification & Referral Successful!*\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🎉 You have joined all required channels and groups.\n"
            f"🌟 Successfully referred by {safe_markdown_text(ref_name)}!\n\n"
            f"Welcome to the bot!",
            parse_mode=ParseMode.MARKDOWN
        )
    else:
        await query.edit_message_text(
            "✅ *Verification Successful!*\n"
            "━━━━━━━━━━━━━━━━━━━━━\n\n"
            "🎉 You have joined all required channels and groups.\n"
            "Welcome to the bot!",
            parse_mode=ParseMode.MARKDOWN
        )
    
    # ড্যাশবোর্ড দেখানো
    display_name = get_display_name(user_data)
    safe_name = safe_markdown_text(display_name)
    
    available_vps = user_data.get('referral_count', 0) // 5
    used_vps = user_data.get('vps_created', 0)
    owner_user = is_owner(user_id)
    can_create = owner_user or available_vps > used_vps
    available_vps_label = "Unlimited" if owner_user else available_vps - used_vps
    
    dashboard = (
        f"👋 *Hello, {safe_name}!*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"╭─[ 📊 User Dashboard ]─╮\n"
        f"│ 👤 NAME: {safe_name}\n"
        f"│ 🆔 USER ID: `{user_id}`\n"
        f"│ 🔗 REFERRALS: {user_data.get('referral_count', 0)}\n"
        f"│ 🌐 VPS CREATED: {user_data.get('vps_created', 0)}\n"
        f"│ 🎫 AVAILABLE VPS: {available_vps_label}\n"
        f"╰─────────────────────╯\n\n"
    )
    
    if owner_user:
        dashboard += "👑 Owner access: Unlimited VPS creation."
    elif can_create:
        dashboard += "✅ *You can create a VPS now!*"
    else:
        needed = 5 - (user_data.get('referral_count', 0) % 5)
        if needed == 0:
            needed = 5
        dashboard += f"⏳ You need *{needed}* more referrals for the next VPS."
    
    await query.message.reply_text(
        dashboard,
        reply_markup=get_main_keyboard(user_id),
        parse_mode=ParseMode.MARKDOWN
    )

# ==================== মেইন কীবোর্ড ====================
def get_main_keyboard(user_id=None):
    keyboard = [
        [
            KeyboardButton("👑 Create VPS"),
            KeyboardButton("🌐 My VPS")
        ],
        [
            KeyboardButton("🔗 Refer & Earn"),
            KeyboardButton("👤 My Profile")
        ],
        [
            KeyboardButton("🏆 Leaderboard")
        ],
        [
            KeyboardButton("🛒 Store"),
            KeyboardButton("📊 System")
        ],
    ]
    
    if user_id and int(user_id) in ADMIN_IDS:
        keyboard.append([KeyboardButton("🛡️ Admin Panel")])
    
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_admin_keyboard():
    keyboard = [
        [KeyboardButton("🔍 User Search")],
        [KeyboardButton("📢 Broadcast")],
        [KeyboardButton("📊 Stats")],
        [KeyboardButton("💰 Manage Balance")],
        [KeyboardButton("🔙 Back to Main Menu")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

def get_cancel_keyboard():
    keyboard = [[KeyboardButton("🔙 Cancel")]]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True)

# ==================== Create VPS ====================
async def create_vps(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    
    user_id = str(update.effective_user.id)
    user_data = get_user_data(user_id)
    
    if not user_data:
        await update.message.reply_text("Please /start first.")
        return
    
    if not user_data.get('is_verified', False):
        not_joined = await check_user_joined_all(update, context)
        if not_joined:
            msg = (
                "🔒 *Verification Required*\n"
                "━━━━━━━━━━━━━━━━━━━━━\n\n"
                "⚠️ You must join all required channels and groups to create VPS.\n\n"
            )
            for item_type, item in not_joined:
                if item_type == 'channel':
                    msg += f"📢 {item['name']}\n"
                else:
                    msg += f"👥 {item['name']}\n"
            
            msg += "\n📌 *Please join all and click Verify.*"
            
            pending = user_data.get('pending_referral')
            await update.message.reply_text(
                msg,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=get_join_keyboard(not_joined, pending)
            )
            return

    if not is_owner(user_id):
        available_vps = user_data.get('referral_count', 0) // 5
        used_vps = user_data.get('vps_created', 0)
        if available_vps <= used_vps:
            needed = 5 - (user_data.get('referral_count', 0) % 5)
            if needed == 0:
                needed = 5
            await update.message.reply_text(
                f"❌ You need {needed} more referrals before creating a new VPS.\n"
                f"📊 Available: {available_vps - used_vps} VPS slots"
            )
            return

    await update.message.reply_text(
        "📝 *Enter your VPS Username:*\n\n"
        "⚠️ Username must be at least 3 characters\n"
        "Send /cancel to cancel.",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=get_cancel_keyboard()
    )
    
    context.user_data['waiting_for_username'] = True

async def handle_username_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get('waiting_for_username'):
        return
    
    text = normalize_stylized(update.message.text.strip())
    
    if text == "🔙 Cancel" or text == "/cancel":
        context.user_data.pop('waiting_for_username', None)
        await update.message.reply_text("❌ VPS creation cancelled.", reply_markup=get_main_keyboard(str(update.effective_user.id)))
        return
    
    if len(text) < 3:
        await update.message.reply_text("❌ Username must be at least 3 characters long! Try again:")
        return
    
    context.user_data['vps_username'] = text
    context.user_data['waiting_for_username'] = False
    context.user_data['waiting_for_password'] = True
    
    await update.message.reply_text(
        "🔑 *Enter your VPS Password:*\n\n"
        "⚠️ Password must be at least 6 characters\n"
        "Send /cancel to cancel.",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=get_cancel_keyboard()
    )

async def handle_password_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get('waiting_for_password'):
        return
    
    text = normalize_stylized(update.message.text.strip())
    
    if text == "🔙 Cancel" or text == "/cancel":
        context.user_data.pop('waiting_for_password', None)
        context.user_data.pop('vps_username', None)
        await update.message.reply_text("❌ VPS creation cancelled.", reply_markup=get_main_keyboard(str(update.effective_user.id)))
        return
    
    if len(text) < 6:
        await update.message.reply_text("❌ Password must be at least 6 characters long! Try again:")
        return
    
    custom_username = context.user_data.get('vps_username')
    custom_password = text
    
    context.user_data.pop('waiting_for_password', None)
    context.user_data.pop('vps_username', None)
    
    user_id = str(update.effective_user.id)
    user_data = get_user_data(user_id)
    
    await update.message.reply_text("⏳ Creating your VPS... Please wait.")
    
    try:
        params = {
            'username': custom_username,
            'password': custom_password,
            'days': '7'
        }
        
        response = requests.get(
            f"{API_BASE_URL}/api/create",
            params=params,
            timeout=60
        )
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get('status') == 'success':
                server_id = result.get('server_id')
                full_url = result.get('full_url')
                expiry_date = result.get('expiry_date')
                ram = result.get('ram')
                disk = result.get('disk')
                server_type = result.get('server_type')
                api_username = result.get('username')
                api_password = result.get('password')
                
                server_info = {
                    'server_id': server_id,
                    'username': custom_username,
                    'password': custom_password,
                    'api_username': api_username,
                    'api_password': api_password,
                    'url': full_url,
                    'expiry': expiry_date,
                    'ram': ram,
                    'disk': disk,
                    'type': server_type
                }
                
                if 'server_list' not in user_data:
                    user_data['server_list'] = []
                user_data['server_list'].append(server_info)
                user_data['vps_created'] = user_data.get('vps_created', 0) + 1
                update_user_data(user_id, user_data)

                try:
                    display_name = get_display_name(user_data)
                    notification_msg = (
                        f"🆕 *New VPS Created!*\n"
                        f"━━━━━━━━━━━━━━━━━━━━━\n"
                        f"👤 *User:* {safe_markdown_text(display_name)}\n"
                        f"🆔 *User ID:* `{user_id}`\n"
                        f"🖥️ *Server ID:* `{server_id}`\n"
                        f"📅 *Expires:* `{expiry_date}`\n"
                        f"💾 *RAM:* `{ram}`\n"
                        f"💽 *Disk:* `{disk}`\n"
                        f"🖥️ *Type:* `{server_type}`\n"
                        f"📊 *Total VPS:* `{user_data.get('vps_created', 0)}`\n"
                        f"━━━━━━━━━━━━━━━━━━━━━\n"
                        f"⏰ *Time:* `{get_current_time()}`"
                    )
                    
                    await context.bot.send_message(
                        chat_id=NOTIFICATION_GROUP_ID,
                        text=notification_msg,
                        parse_mode=ParseMode.MARKDOWN
                    )
                except Exception as e:
                    logger.error(f"Failed to send notification: {e}")

                if is_owner(user_id):
                    remaining = "Unlimited"
                else:
                    available_vps = user_data.get('referral_count', 0) // 5
                    used_vps = user_data.get('vps_created', 0)
                    remaining = available_vps - used_vps

                text = (
                    f"🎉 *VPS Created Successfully!*\n\n"
                    f"╭─[ 📊 Server Details ]─╮\n"
                    f"│ 🆔 ID: `{server_id}`\n"
                    f"│ 👤 Username: `{custom_username}`\n"
                    f"│ 🔑 Password: `{custom_password}`\n"
                    f"│ 📅 Expires: `{expiry_date}`\n"
                    f"│ 💾 RAM: `{ram}`\n"
                    f"│ 💽 Disk: `{disk}`\n"
                    f"│ 🖥️ Type: `{server_type}`\n"
                    f"╰─────────────────────╯\n\n"
                    f"🔗 *Access URL:* {full_url}\n\n"
                    f"📊 Remaining VPS slots: {remaining}\n\n"
                    f"⚠️ Save your credentials safely!"
                )
                await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN, reply_markup=get_main_keyboard(user_id))
            else:
                error_msg = result.get('message', 'Unknown error')
                await update.message.reply_text(
                    f"❌ API Error: {error_msg}",
                    reply_markup=get_main_keyboard(user_id)
                )
        else:
            await update.message.reply_text(
                f"❌ Server Error {response.status_code}\n{response.text[:200]}",
                reply_markup=get_main_keyboard(user_id)
            )
            
    except requests.exceptions.Timeout:
        await update.message.reply_text("❌ Request timeout. Please try again.", reply_markup=get_main_keyboard(user_id))
    except requests.exceptions.ConnectionError:
        await update.message.reply_text("❌ Cannot connect to server. Please try again later.", reply_markup=get_main_keyboard(user_id))
    except Exception as e:
        logger.error(f"Create VPS Error: {e}")
        await update.message.reply_text(f"❌ Error: {str(e)[:200]}", reply_markup=get_main_keyboard(user_id))

# ==================== My VPS ====================
async def my_vps(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    
    user_id = str(update.effective_user.id)
    user_data = get_user_data(user_id)
    
    if not user_data or not user_data.get('server_list'):
        await update.message.reply_text("❌ You have no active VPS.")
        return
    
    keyboard = []
    for idx, server in enumerate(user_data['server_list']):
        server_id = server.get('server_id', 'Unknown')
        display_name = server.get('username', server_id)
        button = InlineKeyboardButton(
            f"🖥️ {display_name}",
            callback_data=f"vps_details_{idx}"
        )
        keyboard.append([button])
    
    keyboard.append([InlineKeyboardButton("🔙 Back to Menu", callback_data="vps_back")])
    
    await update.message.reply_text(
        "🌐 *Your Active VPS List:*\n\nSelect a VPS to view full details:",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def vps_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.message.chat.type != "private":
        await query.edit_message_text("❌ Please use this in private chat.")
        return
    
    user_id = str(query.from_user.id)
    user_data = get_user_data(user_id)
    
    if not user_data:
        await query.edit_message_text("❌ User data not found. Please /start.")
        return
    
    data = query.data
    
    if data == "vps_back":
        await query.edit_message_text("🔙 Returning to main menu...", reply_markup=None)
        await query.message.reply_text(
            "👋 Welcome back! Use the buttons below:",
            reply_markup=get_main_keyboard(user_id)
        )
        return
    
    if data.startswith("vps_details_"):
        try:
            idx = int(data.split("_")[2])
            server_list = user_data.get('server_list', [])
            
            if idx >= len(server_list):
                await query.edit_message_text("❌ VPS not found.")
                return
            
            server = server_list[idx]
            
            details = (
                f"🖥️ *VPS Details*\n\n"
                f"╭─[ 📊 Server Information ]─╮\n"
                f"│ 🆔 Server ID: `{server.get('server_id', 'N/A')}`\n"
                f"│ 👤 Username: `{server.get('username', 'N/A')}`\n"
                f"│ 🔑 Password: `{server.get('password', 'N/A')}`\n"
                f"│ 📅 Expires: `{server.get('expiry', 'N/A')}`\n"
                f"│ 💾 RAM: `{server.get('ram', 'N/A')}`\n"
                f"│ 💽 Disk: `{server.get('disk', 'N/A')}`\n"
                f"│ 🖥️ Type: `{server.get('type', 'N/A')}`\n"
                f"╰──────────────────────────╯\n\n"
                f"🔗 *Access URL:* {server.get('url', 'N/A')}"
            )
            
            keyboard = [
                [InlineKeyboardButton("🔙 Back to List", callback_data="vps_list")]
            ]
            
            await query.edit_message_text(
                details,
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
            
        except (IndexError, ValueError) as e:
            logger.error(f"VPS details error: {e}")
            await query.edit_message_text("❌ Error loading VPS details.")
        return
    
    if data == "vps_list":
        server_list = user_data.get('server_list', [])
        if not server_list:
            await query.edit_message_text("❌ You have no active VPS.")
            return
        
        keyboard = []
        for idx, server in enumerate(server_list):
            server_id = server.get('server_id', 'Unknown')
            display_name = server.get('username', server_id)
            button = InlineKeyboardButton(
                f"🖥️ {display_name}",
                callback_data=f"vps_details_{idx}"
            )
            keyboard.append([button])
        
        keyboard.append([InlineKeyboardButton("🔙 Back to Menu", callback_data="vps_back")])
        
        await query.edit_message_text(
            "🌐 *Your Active VPS List:*\n\nSelect a VPS to view full details:",
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

# ==================== Store & System ====================
async def store(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    user_id = str(update.effective_user.id)
    user_data = get_user_data(user_id) or {}
    referrals = int(user_data.get("referral_count", 0) or 0)
    if is_owner(user_id):
        access_text = "👑 Owner Access: Unlimited VPS creation."
    else:
        available = max(0, referrals // 5 - int(user_data.get("vps_created", 0) or 0))
        access_text = f"🎫 Available free VPS: {available}"
    message = (
        "🛒 *SHAPPNO VPS STORE*\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🎁 Referral Reward: 5 referrals = 1 free VPS.\n"
        f"🔗 Your referrals: `{referrals}`\n"
        f"{access_text}\n\n"
        "For paid plans or balance assistance, contact the bot administrator."
    )
    await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN,
                                    reply_markup=get_main_keyboard(user_id))


async def system(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    data = load_data()
    total_users = len(data)
    total_vps = sum(len(info.get("server_list", [])) for info in data.values()
                    if isinstance(info, dict) and isinstance(info.get("server_list", []), list))
    verified = sum(1 for info in data.values()
                   if isinstance(info, dict) and info.get("is_verified", False))
    message = (
        "📊 *SHAPPNO SYSTEM STATUS*\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🤖 Bot: 🟢 Online\n"
        "🗄️ Database: 🟢 Accessible\n"
        f"👥 Registered Users: `{total_users}`\n"
        f"✅ Verified Users: `{verified}`\n"
        f"🌐 VPS Records: `{total_vps}`\n"
        f"🕒 Updated: `{get_current_time()}`"
    )
    await update.message.reply_text(message, parse_mode=ParseMode.MARKDOWN,
                                    reply_markup=get_main_keyboard(str(update.effective_user.id)))


# ==================== অন্যান্য ফাংশন ====================
async def my_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    
    user_id = str(update.effective_user.id)
    user_data = get_user_data(user_id)
    if not user_data:
        await update.message.reply_text("Please /start first.")
        return
    
    display_name = get_display_name(user_data)
    safe_name = safe_markdown_text(display_name)
    
    available_vps = user_data.get('referral_count', 0) // 5
    used_vps = user_data.get('vps_created', 0)
    
    text = (
        f"👤 *User Profile*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"ID: `{user_id}`\n"
        f"Name: {safe_name}\n"
        f"Referrals: {user_data.get('referral_count', 0)}\n"
        f"VPS Created: {user_data.get('vps_created', 0)}\n"
        f"Available VPS: {available_vps - used_vps}\n"
        f"Verified: {'✅ Yes' if user_data.get('is_verified', False) else '❌ No'}\n"
    )
    
    if user_data.get('referred_by'):
        ref_by = user_data.get('referred_by')
        ref_data = get_user_data(ref_by)
        if ref_data:
            ref_name = get_display_name(ref_data)
            text += f"Referred by: {safe_markdown_text(ref_name)}\n"
    
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)

async def refer_earn(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    
    user_id = str(update.effective_user.id)
    bot_username = context.bot.username
    link = f"https://t.me/{bot_username}?start=SHAPPNO_{user_id}"
    
    user_data = get_user_data(user_id)
    referrals = user_data.get('referral_count', 0) if user_data else 0
    
    text = (
        f"🔗 *Your Referral Link:*\n"
        f"`{link}`\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎁 *5 Referrals = 1 Free VPS!*\n"
        f"📊 *Current Referrals:* `{referrals}`\n\n"
        f"📌 *How it works:*\n"
        f"┌─────────────────────\n"
        f"│ 1️⃣ Share your link\n"
        f"│ 2️⃣ Friend joins via link\n"
        f"│ 3️⃣ You get +1 referral\n"
        f"│ 4️⃣ Get VPS at 5 referrals\n"
        f"└─────────────────────\n\n"
        f"💪 *Share now and earn unlimited VPS!*"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)

async def leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    
    data = load_data()
    sorted_users = sorted(data.items(), key=lambda x: x[1].get('referral_count', 0), reverse=True)[:10]
    msg = "🏆 *Top 10 Referrers:*\n━━━━━━━━━━━━━━━━━━━━━\n"
    for i, (uid, info) in enumerate(sorted_users, 1):
        display_name = get_display_name(info)
        safe_name = safe_markdown_text(display_name)
        msg += f"{i}. {safe_name} - {info.get('referral_count', 0)} refs\n"
    await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN)

# ==================== অ্যাডমিন ফাংশন ====================
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    
    user_id = str(update.effective_user.id)
    if int(user_id) not in ADMIN_IDS:
        await update.message.reply_text("❌ You are not an admin.")
        return
    
    text = (
        f"🛡️ *Admin Panel*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"Welcome to the admin control panel.\n"
        f"Select an option below:"
    )
    
    await update.message.reply_text(
        text,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=get_admin_keyboard()
    )

async def admin_user_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    
    user_id = str(update.effective_user.id)
    if int(user_id) not in ADMIN_IDS:
        await update.message.reply_text("❌ You are not an admin.")
        return
    
    await update.message.reply_text(
        "🔍 *Enter user ID or @username to search:*\n\n"
        "Example: `123456789` or `@username`\n"
        "Send /cancel to cancel.",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=get_cancel_keyboard()
    )
    
    context.user_data['admin_search_mode'] = True

async def handle_admin_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get('admin_search_mode'):
        return
    
    text = normalize_stylized(update.message.text.strip())
    
    if text == "🔙 Cancel" or text == "/cancel":
        context.user_data.pop('admin_search_mode', None)
        await update.message.reply_text("❌ Search cancelled.", reply_markup=get_admin_keyboard())
        return
    
    data = load_data()
    found_id = None
    
    if text.startswith('@'):
        search_username = text[1:].lower()
        for uid, info in data.items():
            stored_username = info.get('username', '').lower()
            if stored_username and stored_username == search_username:
                found_id = uid
                break
            display_name = info.get('display_name', '').lower()
            if display_name and (display_name == search_username or display_name == f"@{search_username}"):
                found_id = uid
                break
    else:
        if text in data:
            found_id = text
        else:
            for uid, info in data.items():
                display_name = info.get('display_name', '').lower()
                if display_name == text.lower():
                    found_id = uid
                    break
                stored_username = info.get('username', '').lower()
                if stored_username and stored_username == text.lower():
                    found_id = uid
                    break
    
    context.user_data.pop('admin_search_mode', None)
    
    if not found_id:
        await update.message.reply_text(
            "❌ User not found.",
            reply_markup=get_admin_keyboard()
        )
        return
    
    target_data = data[found_id]
    display_name = get_display_name(target_data)
    username = target_data.get('username', '')
    
    available_vps = target_data.get('referral_count', 0) // 5
    used_vps = target_data.get('vps_created', 0)
    
    text = (
        f"👤 *User Details*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"🆔 ID: `{found_id}`\n"
        f"📛 Name: {safe_markdown_text(display_name)}\n"
    )
    if username:
        text += f"👤 Username: @{safe_markdown_text(username)}\n"
    text += (
        f"🔗 Referrals: `{target_data.get('referral_count', 0)}`\n"
        f"🖥️ VPS Created: `{target_data.get('vps_created', 0)}`\n"
        f"🎫 Available VPS: `{available_vps - used_vps}`\n"
        f"✅ Verified: `{target_data.get('is_verified', False)}`\n"
        f"🌟 Referred By: `{target_data.get('referred_by', 'None')}`\n"
        f"📌 Has Used Referral: `{target_data.get('has_used_referral', False)}`\n"
        f"📝 Pending Referral: `{target_data.get('pending_referral', 'None')}`\n"
        f"🔄 First Start: `{target_data.get('first_start', False)}`"
    )
    
    keyboard = [
        [InlineKeyboardButton("➕ Add 1 Ref", callback_data=f"adm_add_{found_id}")],
        [InlineKeyboardButton("➖ Remove 1 Ref", callback_data=f"adm_remove_{found_id}")],
        [InlineKeyboardButton("✏️ Set Exact Count", callback_data=f"adm_set_{found_id}")],
        [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="adm_back")]
    ]
    
    await update.message.reply_text(
        text,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def admin_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    
    user_id = str(update.effective_user.id)
    if int(user_id) not in ADMIN_IDS:
        await update.message.reply_text("❌ You are not an admin.")
        return
    
    data = load_data()
    total_users = len(data)
    
    await update.message.reply_text(
        f"📢 *Broadcast Message*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👥 Total Users: `{total_users}`\n\n"
        f"📝 Send me the message you want to broadcast.\n"
        f"Message can contain text, emojis, and formatting.\n\n"
        f"Send /cancel to cancel.",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=get_cancel_keyboard()
    )
    
    context.user_data['broadcast_mode'] = True

async def handle_broadcast_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get('broadcast_mode'):
        return
    
    text = normalize_stylized(update.message.text.strip())
    
    if text == "🔙 Cancel" or text == "/cancel":
        context.user_data.pop('broadcast_mode', None)
        context.user_data.pop('broadcast_message', None)
        await update.message.reply_text("❌ Broadcast cancelled.", reply_markup=get_admin_keyboard())
        return
    
    context.user_data['broadcast_message'] = text
    context.user_data.pop('broadcast_mode', None)
    
    data = load_data()
    total_users = len(data)
    
    # Escape the message for Markdown to avoid parsing errors
    escaped_message = escape_markdown(text)
    
    preview_text = (
        f"📢 *Broadcast Preview*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👥 Total Users: `{total_users}`\n\n"
        f"📝 *Message:*\n"
        f"{escaped_message}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ *Confirm to send this message to all users.*"
    )
    
    keyboard = [
        [
            InlineKeyboardButton("✅ Confirm Broadcast", callback_data="broadcast_confirm")
        ],
        [
            InlineKeyboardButton("❌ Cancel", callback_data="broadcast_cancel")
        ]
    ]
    
    await update.message.reply_text(
        preview_text,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    
    context.user_data['broadcast_preview'] = escaped_message

async def broadcast_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.message.chat.type != "private":
        await query.edit_message_text("❌ Please use this in private chat.")
        return
    
    user_id = str(query.from_user.id)
    if int(user_id) not in ADMIN_IDS:
        await query.edit_message_text("❌ You are not an admin.")
        return
    
    action = query.data
    
    if action == "broadcast_cancel":
        context.user_data.pop('broadcast_message', None)
        context.user_data.pop('broadcast_preview', None)
        await query.edit_message_text("❌ Broadcast cancelled.")
        await query.message.reply_text("🛡️ Admin Panel:", reply_markup=get_admin_keyboard())
        return
    
    if action == "broadcast_confirm":
        message = context.user_data.get('broadcast_preview')
        original_message = context.user_data.get('broadcast_message')
        if not message:
            await query.edit_message_text("❌ No message to broadcast.")
            return
        
        await query.edit_message_text(
            "📤 *Broadcast Started!*\n"
            "━━━━━━━━━━━━━━━━━━━━━\n\n"
            "⏳ Sending message to all users...\n"
            "This may take a few moments.",
            parse_mode=ParseMode.MARKDOWN
        )
        
        # Send the original unescaped message to users, escaped version only for preview
        asyncio.create_task(send_broadcast(update, context, original_message, query))
        
        context.user_data.pop('broadcast_message', None)
        context.user_data.pop('broadcast_preview', None)

async def send_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE, message: str, query):
    try:
        data = load_data()
        total = len(data)
        success = 0
        failed = 0
        
        progress_msg = await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=f"📤 Broadcasting... 0/{total} sent"
        )
        
        for idx, uid in enumerate(data.keys()):
            try:
                # Send as plain text (no Markdown) to avoid parsing errors
                await context.bot.send_message(
                    chat_id=int(uid),
                    text=message,
                    parse_mode=None  # Send as plain text
                )
                success += 1
            except Exception as e:
                failed += 1
                logger.error(f"Failed to send to {uid}: {e}")
            
            if (idx + 1) % 10 == 0:
                try:
                    await progress_msg.edit_text(
                        f"📤 Broadcasting... {idx + 1}/{total} sent\n"
                        f"✅ Success: {success}\n"
                        f"❌ Failed: {failed}"
                    )
                except:
                    pass
            
            await asyncio.sleep(0.05)
        
        final_text = (
            f"✅ *Broadcast Completed!*\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"👥 Total Users: `{total}`\n"
            f"✅ Success: `{success}`\n"
            f"❌ Failed: `{failed}`\n\n"
            f"📝 Message sent successfully to {success} users."
        )
        
        await progress_msg.edit_text(final_text, parse_mode=ParseMode.MARKDOWN)
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text="🛡️ Admin Panel:",
            reply_markup=get_admin_keyboard()
        )
        
    except Exception as e:
        logger.error(f"Broadcast error: {e}")
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=f"❌ Broadcast error: {str(e)[:200]}",
            reply_markup=get_admin_keyboard()
        )

async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    
    user_id = str(update.effective_user.id)
    if int(user_id) not in ADMIN_IDS:
        await update.message.reply_text("❌ You are not an admin.")
        return
    
    data = load_data()
    total_users = len(data)
    verified_users = sum(1 for u in data.values() if u.get('is_verified', False))
    
    total_referrals = 0
    total_vps = 0
    active_users = 0
    
    for uid, info in data.items():
        total_referrals += info.get('referral_count', 0)
        total_vps += info.get('vps_created', 0)
        if info.get('server_list') and len(info.get('server_list', [])) > 0:
            active_users += 1
    
    text = (
        f"📊 *System Statistics*\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👥 Total Users: `{total_users}`\n"
        f"✅ Verified Users: `{verified_users}`\n"
        f"🟢 Active Users: `{active_users}`\n"
        f"🔗 Total Referrals: `{total_referrals}`\n"
        f"🖥️ Total VPS Created: `{total_vps}`\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"📅 Updated: `{get_current_time()}`"
    )
    
    await update.message.reply_text(text, parse_mode=ParseMode.MARKDOWN)

async def admin_manage_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return

    user_id = str(update.effective_user.id)
    if not is_owner(user_id):
        await update.message.reply_text("❌ You are not an admin.")
        return

    context.user_data['admin_search_mode'] = True
    context.user_data.pop('admin_set_target', None)
    await update.message.reply_text(
        "💰 Manage Balance\n\nEnter the user's Telegram ID or @username.\n\nSend /cancel to cancel.",
        reply_markup=get_cancel_keyboard()
    )

# ==================== অ্যাডমিন Callback (নোটিফিকেশন সহ) ====================
async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.message.chat.type != "private":
        await query.edit_message_text("❌ Please use this in private chat.")
        return
    
    admin_id = str(query.from_user.id)
    if int(admin_id) not in ADMIN_IDS:
        await query.edit_message_text("❌ You are not an admin.")
        return
    
    data = query.data
    
    if data == "adm_back":
        await query.edit_message_text("🛡️ Admin Panel:", reply_markup=None)
        await query.message.reply_text("🛡️ Admin Panel:", reply_markup=get_admin_keyboard())
        return
    
    if data == "adm_search":
        await query.edit_message_text(
            "🔍 *Enter user ID or @username to search:*\n\n"
            "Example: `123456789` or `@username`\n"
            "Send /cancel to cancel.",
            parse_mode=ParseMode.MARKDOWN
        )
        context.user_data['admin_search_mode'] = True
        return
    
    parts = data.split('_')
    if len(parts) >= 3 and parts[0] == "adm":
        action = parts[1]
        target_id = parts[2]
        
        user_data = get_user_data(target_id)
        if not user_data:
            await query.edit_message_text("❌ User not found.")
            return
        
        display_name = get_display_name(user_data)
        old_count = user_data.get('referral_count', 0)
        new_count = old_count
        
        if action == "add":
            new_count = old_count + 1
            user_data['referral_count'] = new_count
            update_user_data(target_id, user_data)
            
            await query.edit_message_text(
                f"✅ Added 1 referral to {safe_markdown_text(display_name)}.\n"
                f"Total: `{new_count}`",
                parse_mode=ParseMode.MARKDOWN
            )
            
        elif action == "remove":
            new_count = max(0, old_count - 1)
            user_data['referral_count'] = new_count
            update_user_data(target_id, user_data)
            
            await query.edit_message_text(
                f"✅ Removed 1 referral from {safe_markdown_text(display_name)}.\n"
                f"Total: `{new_count}`",
                parse_mode=ParseMode.MARKDOWN
            )
            
        elif action == "set":
            context.user_data['admin_set_target'] = target_id
            await query.edit_message_text(
                "📝 Reply with the number you want to set as their referral count.\n"
                "Send /cancel to cancel."
            )
            return
        
        # ইউজারকে নোটিফিকেশন পাঠান
        try:
            if action == "add":
                change_text = f"➕ +1 referral added"
            elif action == "remove":
                change_text = f"➖ -1 referral removed"
            else:
                change_text = f"✏️ Referral count updated"
            
            notification_msg = (
                f"📊 *Balance Updated!*\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"👤 *User:* {safe_markdown_text(display_name)}\n"
                f"🆔 *ID:* `{target_id}`\n\n"
                f"📝 *Update:* {change_text}\n"
                f"📊 *New Balance:* `{new_count}` referrals\n"
                f"━━━━━━━━━━━━━━━━━━━━━\n"
                f"⏰ *Time:* `{get_current_time()}`"
            )
            
            await context.bot.send_message(
                chat_id=int(target_id),
                text=notification_msg,
                parse_mode=ParseMode.MARKDOWN
            )
            logger.info(f"Sent balance update notification to {target_id}")
            
        except Exception as e:
            logger.error(f"Failed to send balance notification to {target_id}: {e}")

async def admin_set_count(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    
    if 'admin_set_target' not in context.user_data:
        return
    
    if int(user_id) not in ADMIN_IDS:
        context.user_data.pop('admin_set_target', None)
        return
    
    text = normalize_stylized(update.message.text.strip())
    
    if text.lower() == "/cancel" or text == "🔙 Cancel":
        context.user_data.pop('admin_set_target', None)
        await update.message.reply_text("❌ Operation cancelled.", reply_markup=get_admin_keyboard())
        return
    
    try:
        count = int(text)
        if count < 0:
            await update.message.reply_text("Please enter 0 or a positive number.")
            return
        target = context.user_data['admin_set_target']
        user_data = get_user_data(target)
        
        if user_data:
            old_count = user_data.get('referral_count', 0)
            user_data['referral_count'] = count
            update_user_data(target, user_data)
            display_name = get_display_name(user_data)
            
            await update.message.reply_text(
                f"✅ Set referral count to `{count}` for {safe_markdown_text(display_name)}.",
                parse_mode=ParseMode.MARKDOWN,
                reply_markup=get_admin_keyboard()
            )
            
            # ইউজারকে নোটিফিকেশন পাঠান
            try:
                notification_msg = (
                    f"📊 *Balance Updated!*\n"
                    f"━━━━━━━━━━━━━━━━━━━━━\n\n"
                    f"👤 *User:* {safe_markdown_text(display_name)}\n"
                    f"🆔 *ID:* `{target}`\n\n"
                    f"📝 *Update:* ✏️ Referral count set to `{count}`\n"
                    f"📊 *New Balance:* `{count}` referrals\n"
                    f"━━━━━━━━━━━━━━━━━━━━━\n"
                    f"⏰ *Time:* `{get_current_time()}`"
                )
                
                await context.bot.send_message(
                    chat_id=int(target),
                    text=notification_msg,
                    parse_mode=ParseMode.MARKDOWN
                )
                logger.info(f"Sent balance set notification to {target}")
                
            except Exception as e:
                logger.error(f"Failed to send balance notification to {target}: {e}")
            
        else:
            await update.message.reply_text("❌ User not found.", reply_markup=get_admin_keyboard())
        
        context.user_data.pop('admin_set_target', None)
        
    except ValueError:
        await update.message.reply_text("❌ Please send a valid integer number. (Send /cancel to cancel)")

# ==================== গ্রুপ মেসেজ হ্যান্ডলার ====================
async def group_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type != "private":
        # Silently ignore group messages
        return

# ==================== মেসেজ হ্যান্ডলার ====================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_private_chat(update):
        return
    
    text = normalize_stylized(update.message.text or "")
    text = " ".join(text.split())
    user_id = str(update.effective_user.id)
    logger.info(f"Received message: {text}")
    
    if context.user_data.get('broadcast_mode'):
        await handle_broadcast_input(update, context)
        return
    
    if context.user_data.get('admin_search_mode'):
        await handle_admin_search(update, context)
        return
    
    if 'admin_set_target' in context.user_data:
        await admin_set_count(update, context)
        return
    
    if context.user_data.get('waiting_for_username'):
        await handle_username_input(update, context)
        return
    
    if context.user_data.get('waiting_for_password'):
        await handle_password_input(update, context)
        return
    
    if text.casefold() == "🛡️ Admin Panel".casefold():
        await admin_panel(update, context)
        return
    
    if text.casefold() == "🔍 User Search".casefold():
        await admin_user_search(update, context)
        return
    
    if text.casefold() == "📢 Broadcast".casefold():
        await admin_broadcast(update, context)
        return
    
    if text.casefold() == "📊 Stats".casefold():
        await admin_stats(update, context)
        return
    
    if text.casefold() == "💰 Manage Balance".casefold():
        await admin_manage_balance(update, context)
        return
    
    if text.casefold() == "🔙 Back to Main Menu".casefold():
        await update.message.reply_text(
            "👋 Returning to main menu...",
            reply_markup=get_main_keyboard(user_id)
        )
        return
    
    if text.casefold() == "👑 Create VPS".casefold():
        await create_vps(update, context)
    elif text.casefold() == "🌐 My VPS".casefold():
        await my_vps(update, context)
    elif text.casefold() == "🔗 Refer & Earn".casefold():
        await refer_earn(update, context)
    elif text.casefold() == "👤 My Profile".casefold():
        await my_profile(update, context)
    elif text.casefold() == "🏆 Leaderboard".casefold():
        await leaderboard(update, context)
    elif text.casefold() == "🛒 Store".casefold():
        await store(update, context)
    elif text.casefold() == "📊 System".casefold():
        await system(update, context)
    elif text.casefold() == "⭐ Gift Stars".casefold():
        await gift_stars(update, context)
    else:
        await update.message.reply_text(
            "❓ Unknown command. Please use the buttons below.",
            reply_markup=get_main_keyboard(user_id)
        )

# ==================== মেইন ফাংশন ====================
def main():
    # Clean up any existing bot instances
    try:
        import signal
        signal.signal(signal.SIGINT, lambda s, f: None)
    except:
        pass
    
    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("cancel", lambda u, c: u.message.reply_text("Operation cancelled.", reply_markup=get_main_keyboard(str(u.effective_user.id)))))
    application.add_handler(CallbackQueryHandler(verify_callback, pattern="^verify"))
    application.add_handler(CallbackQueryHandler(admin_callback, pattern="^adm_"))
    application.add_handler(CallbackQueryHandler(broadcast_callback, pattern="^broadcast_"))
    application.add_handler(CallbackQueryHandler(vps_callback, pattern="^vps_"))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("🤖 Bot is running...")
    application.run_polling(allowed_updates=Update.ALL_TYPES, stop_signals=None)

if __name__ == '__main__':
    main()