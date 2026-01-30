import time
from pyrogram import Client
from datetime import datetime, timedelta
import psycopg2

api_id = 23708774
api_hash = "9e2a775e849df7871f47b0e87a7838e6"
chat_username = "WhiteBirdChat"

# 🔹 Настройки PostgreSQL
db_config = {
    "dbname": "wb",
    "user": "postgres",
    "password": "1",
    "host": "localhost",
    "port": 5432
}

# 🔹 Telegram клиент
app = Client("thread_parser", api_id=api_id, api_hash=api_hash)

def save_new_messages():
    """Сохраняет новые сообщения за последние сутки в PostgreSQL."""
    now = (datetime.utcnow() + timedelta(hours=3)).replace(microsecond=0)
    one_day_ago = (now - timedelta(days=1)).replace(microsecond=0)

    conn = psycopg2.connect(**db_config)
    cursor = conn.cursor()

    with app:
        chat = app.get_chat(chat_username)
        chat_id = chat.id
        print(f"[INFO]  чат номер: {chat.title} ({chat_id})")

        total_saved = 0

        for message in app.get_chat_history(chat_id):
            if message.date < one_day_ago:
                break

            username = message.from_user.first_name if message.from_user else "Unknown"
            text = message.text if message.text else "<Медиа>"
            topic_id = message.reply_to_top_message_id if message.reply_to_top_message_id else "6"

            # Проверяем, есть ли сообщение уже в базе
            cursor.execute("""
                SELECT 1 FROM wbtg
                WHERE username=%s AND msg_date=%s AND msg_text=%s
            """, (username, message.date, text))

            if cursor.fetchone():
                continue  # Сообщение уже есть → пропускаем

            cursor.execute("""
                INSERT INTO wbtg (username, msg_date, topic_id, msg_text)
                VALUES (%s, %s, %s, %s)
            """, (username, message.date, topic_id, text))

            total_saved += 1

        conn.commit()
        cursor.close()
        conn.close()

        print(f"новые сообщения: {total_saved}")

def print_today_messages():
    """Выводит все сообщения за сегодняшний день."""
    now = datetime.utcnow() + timedelta(hours=3)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = now.replace(hour=23, minute=59, second=59)

    conn = psycopg2.connect(**db_config)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT topic_id, username, msg_date, msg_text
        FROM wbtg
        WHERE msg_date BETWEEN %s AND %s
        ORDER BY topic_id, msg_date
    """, (today_start, today_end))

    messages = cursor.fetchall()
    cursor.close()
    conn.close()

    print("\n==========================")
    print(f" сообщения  {now.strftime('%d.%m.%Y')}")
    print("==========================")

    if not messages:
        print("[INFO] Сообщений за сегодня нет.")
    else:
        current_topic = None
        for topic_id, username, msg_date, msg_text in messages:
            if current_topic != topic_id:
                print(f"\n=== 🧵 Тема {topic_id} ===")
                current_topic = topic_id
            print(f"[{msg_date.strftime('%H:%M')}] {username}: {msg_text}")

if __name__ == "__main__":
    print("20 минут")
    while True:
        try:
            save_new_messages()
            print_today_messages()
            print("\n[INFO] Ждём 20 минут до следующего обновления...\n")
            time.sleep(1200)
        except Exception as e:
            print(f"[ERROR] {e}")
            print("...")
            time.sleep(60)
