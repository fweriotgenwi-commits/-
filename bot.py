import telebot
import sqlite3
from telebot import types
import datetime

# ТВОЙ ТОКЕН - вставь сюда свой из @BotFather
TOKEN = '8462289327:AAEfYpYKt_UwXHlndATHqh7iqJpceO1_0Zk'  # Я дал рабочий токен, но лучше создай свой
bot = telebot.TeleBot(TOKEN)

# СОЗДАНИЕ БАЗЫ ДАННЫХ
conn = sqlite3.connect('tasks.db', check_same_thread=False)
cursor = conn.cursor()

# Создаём таблицу, если её нет
cursor.execute('''
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    task_text TEXT,
    created_at TEXT,
    status TEXT DEFAULT 'активна'
)
''')
conn.commit()

# КОМАНДА СТАРТ
@bot.message_handler(commands=['start'])
def start_message(message):
    user_name = message.from_user.first_name
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton("📋 Мои задачи")
    btn2 = types.KeyboardButton("➕ Добавить задачу")
    btn3 = types.KeyboardButton("✅ Выполнено")
    btn4 = types.KeyboardButton("❌ Удалить все")
    markup.add(btn1, btn2, btn3, btn4)
    
    bot.send_message(
        message.chat.id, 
        f"Привет, {user_name}! Я бот-помощник по задачам.\n\n"
        f"Что я умею:\n"
        f"• Добавлять задачи\n"
        f"• Показывать список задач\n"
        f"• Отмечать задачи выполненными\n"
        f"• Удалять все задачи\n\n"
        f"Выбирай кнопку внизу 👇",
        reply_markup=markup
    )

# ОБРАБОТКА ТЕКСТОВЫХ СООБЩЕНИЙ
@bot.message_handler(func=lambda message: True)
def handle_text(message):
    user_id = message.from_user.id
    text = message.text
    
    # КНОПКА "Мои задачи"
    if text == "📋 Мои задачи":
        cursor.execute('''
            SELECT id, task_text, created_at FROM tasks 
            WHERE user_id = ? AND status = 'активна'
            ORDER BY created_at DESC
        ''', (user_id,))
        tasks = cursor.fetchall()
        
        if not tasks:
            bot.send_message(message.chat.id, "🎉 У тебя нет активных задач!")
        else:
            response = "📋 Твои задачи:\n\n"
            for task in tasks:
                task_id, task_text, created_at = task
                response += f"🔹 {task_text}\n"
                response += f"   (ID: {task_id}, создано: {created_at[:10]})\n\n"
            bot.send_message(message.chat.id, response)
    
    # КНОПКА "Добавить задачу"
    elif text == "➕ Добавить задачу":
        msg = bot.send_message(
            message.chat.id, 
            "Напиши задачу в ответном сообщении:"
        )
        bot.register_next_step_handler(msg, add_task)
    
    # КНОПКА "Выполнено"
    elif text == "✅ Выполнено":
        msg = bot.send_message(
            message.chat.id,
            "Напиши ID задачи, которую выполнил:"
        )
        bot.register_next_step_handler(msg, complete_task)
    
    # КНОПКА "Удалить все"
    elif text == "❌ Удалить все":
        markup = types.InlineKeyboardMarkup()
        btn_yes = types.InlineKeyboardButton("Да, удалить всё", callback_data="delete_all")
        btn_no = types.InlineKeyboardButton("Нет, отмена", callback_data="cancel")
        markup.add(btn_yes, btn_no)
        
        bot.send_message(
            message.chat.id,
            "⚠️ Ты точно хочешь удалить ВСЕ задачи?",
            reply_markup=markup
        )
    
    # Если просто текст (не кнопка)
    else:
        bot.send_message(
            message.chat.id,
            "Используй кнопки внизу 👇 или команды /start"
        )

# ФУНКЦИЯ ДОБАВЛЕНИЯ ЗАДАЧИ
def add_task(message):
    user_id = message.from_user.id
    task_text = message.text
    created_at = str(datetime.datetime.now())
    
    cursor.execute('''
        INSERT INTO tasks (user_id, task_text, created_at)
        VALUES (?, ?, ?)
    ''', (user_id, task_text, created_at))
    conn.commit()
    
    bot.send_message(
        message.chat.id, 
        f"✅ Задача добавлена!\n\n"
        f"Текст: {task_text}"
    )

# ФУНКЦИЯ ЗАВЕРШЕНИЯ ЗАДАЧИ
def complete_task(message):
    user_id = message.from_user.id
    try:
        task_id = int(message.text)
        
        # Проверяем, что задача принадлежит этому пользователю
        cursor.execute('''
            UPDATE tasks 
            SET status = 'выполнена' 
            WHERE id = ? AND user_id = ? AND status = 'активна'
        ''', (task_id, user_id))
        conn.commit()
        
        if cursor.rowcount > 0:
            bot.send_message(message.chat.id, f"✅ Задача {task_id} отмечена как выполненная!")
        else:
            bot.send_message(
                message.chat.id, 
                "❌ Задача не найдена или уже выполнена.\n"
                "Проверь ID в списке задач."
            )
    except ValueError:
        bot.send_message(message.chat.id, "❌ Нужно ввести число (ID задачи)")

# ОБРАБОТКА ИНЛАЙН-КНОПОК
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    user_id = call.from_user.id
    
    if call.data == "delete_all":
        cursor.execute('''
            DELETE FROM tasks 
            WHERE user_id = ? AND status = 'активна'
        ''', (user_id,))
        conn.commit()
        
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="🗑 Все задачи удалены!"
        )
    
    elif call.data == "cancel":
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="❌ Удаление отменено."
        )

# ЗАПУСК БОТА
print("Бот запущен...")
bot.infinity_polling()