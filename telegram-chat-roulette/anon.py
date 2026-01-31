import os
import random
import threading
import time

import telebot
from telebot import types

global debug
debug = True


def cleanup_number_game(player_id):
    """Очищает данные игры для указанного игрока и его партнера"""
    if player_id in number_game_pairs:
        partner_id = number_game_pairs[player_id]

        # Удаляем партнера из словарей
        if partner_id in number_game_pairs:
            del number_game_pairs[partner_id]
        if partner_id in number_to_guess:
            del number_to_guess[partner_id]

        # Удаляем самого игрока
        del number_game_pairs[player_id]
        if player_id in number_to_guess:
            del number_to_guess[player_id]


# Загружаем список забаненных
banned = set()

if os.path.exists("banned-users.txt"):
    with open("banned-users.txt", "r") as f:
        for line in f:
            line = line.strip()
            if line.isdigit():
                banned.add(int(line))


if os.path.exists("all-users.txt"):
    with open("all-users.txt", "r") as f:
        for line in f:
            line = line.strip()
            if line.isdigit():
                users.add(int(line))

# Инициализация бота
with open("token.txt", "r") as f:
    TOKEN = f.read().strip()

bot = telebot.TeleBot(TOKEN)

global onlineqq
onlineqq = 0

wait_ids = []

admin_ids = []  # [Данные удалены]

get_console = []

# Словарь вместо динамических globals()
chat_pairs = {}  # userid -> otheruserid

number_games = {}  # {host_id: {"player_id": player_id, "number": number}}

number_game_pairs = {}  # {host_id: player_id, player_id: host_id} - двусторонний словарь
number_to_guess = {}  # {player_id: number} - у каждого игрока есть число для угадывания

global greeting_text

with open("greeting.txt", "r", encoding="utf-8") as f:
    template = f.read()

greeting_text = template.format(onlineq=onlineqq)


def safe_send_message(user_id, text, **kwargs):
    """Безопасная отправка сообщения с обработкой блокировки"""
    try:
        bot.send_message(user_id, text, **kwargs)
        return True
    except telebot.apihelper.ApiTelegramException as e:
        if e.error_code == 403:  # Forbidden: bot was blocked by the user
            print(
                f"Пользователь {user_id} заблокировал бота. Автоматическая очистка..."
            )
            cleanup_blocked_user(user_id)
            return False
        else:
            print(f"Ошибка отправки сообщения пользователю {user_id}: {e}")
            return False
    except Exception as e:
        print(f"Неожиданная ошибка при отправке сообщения {user_id}: {e}")
        return False


def debug_log(message_text):
    """Отправка отладочных сообщений всем админам в get_console"""
    if debug:
        for admin_id in get_console:
            safe_send_message(admin_id, message_text)


def cleanup_blocked_user(user_id):
    """Автоматическая очистка заблокировавшего пользователя из всех списков"""
    global onlineqq

    # Убираем из очереди ожидания
    if user_id in wait_ids:
        wait_ids.remove(user_id)
        print(f"Пользователь {user_id} удалён из списка ожидания")

    # Если пользователь в диалоге
    if user_id in chat_pairs:
        other_user = chat_pairs.get(user_id)

        # Уведомляем собеседника
        safe_send_message(other_user, "<Диалог прерван - собеседник заблокировал бота>")

        # Удаляем пару
        chat_pairs.pop(user_id, None)
        chat_pairs.pop(other_user, None)

        onlineqq -= 2
        print(f"Пользователь {user_id} удалён из активного диалога с {other_user}")


@bot.message_handler(commands=["start"])
def start(message):
    userid = message.from_user.id

    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    if message.from_user.id in users:
        print("Сус")

    else:
        users.add(userid)
        # Записываем в файл
        with open("all-users.txt", "a") as f:
            f.write(str(userid) + "\n")

    print(
        str(userid)
        + " (@"
        + str(message.from_user.username)
        + ")"
        + " использует /start"
    )

    debug_log(
        str(userid)
        + " (@"
        + str(message.from_user.username)
        + ")"
        + " использует /start"
    )

    onlineinbott = onlineqq

    if len(wait_ids) > 0:
        onlineinbott = onlineinbott + 1

    greeting_text = template.format(onlineq=onlineinbott)

    safe_send_message(userid, greeting_text, parse_mode="HTML")


@bot.message_handler(commands=["search"])
def activate(message):
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    bot.reply_to(message, "<Эта функция пока недоступна>")


@bot.message_handler(commands=["stats"])
def status(message):
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    bot.reply_to(message, "Эта функция пока недоступна.")


@bot.message_handler(commands=["changestats"])
def activate(message):
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    bot.reply_to(message, "<Эта функция пока недоступна>")


@bot.message_handler(commands=["next"])
def activate(message):
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    userid = message.from_user.id

    print(str(userid) + " использует функцию /next")

    debug_log(
        str(userid) + " (@" + str(message.from_user.username) + ")"
        " использует функцию /next"
    )

    # Очищаем данные игры, если пользователь участвовал
    if userid in number_game_pairs:
        cleanup_number_game(userid)

    # Если уже был диалог — прерываем его перед постановкой в очередь
    otheruserid = chat_pairs.get(userid)
    if otheruserid:
        safe_send_message(userid, "<Диалог прерван вами>")
        safe_send_message(otheruserid, "<Диалог прерван собеседником>")

        # Также очищаем игру для собеседника
        if otheruserid in number_game_pairs:
            cleanup_number_game(otheruserid)

        # Удаляем пару
        chat_pairs.pop(userid, None)
        chat_pairs.pop(otheruserid, None)

        global onlineqq
        onlineqq -= 2

    if userid in wait_ids:
        bot.reply_to(message, "<Вы уже ищете собеседника>")

    else:
        wait_ids.append(userid)
        bot.reply_to(message, "<Вы в списке ожидания>")
        if onlineqq < 20:
            bot.reply_to(
                message,
                "<Сейчас маленький онлайн в боте, ожидание может занять время>",
            )


@bot.message_handler(commands=["stop"])
def activate(message):
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    global onlineqq
    userid = message.from_user.id

    print(str(userid) + " использует функцию /stop")

    debug_log(
        str(userid) + " (@" + str(message.from_user.username) + ")"
        " использует функцию /stop"
    )

    # Очищаем данные игры
    if userid in number_game_pairs:
        cleanup_number_game(userid)

    otheruserid = chat_pairs.get(userid)

    if otheruserid:
        # Также очищаем игру для собеседника
        if otheruserid in number_game_pairs:
            cleanup_number_game(otheruserid)

        # Уведомляем обоих
        safe_send_message(userid, "<Диалог прерван вами>")
        safe_send_message(otheruserid, "<Диалог прерван собеседником>")

        # Удаляем пару
        chat_pairs.pop(userid, None)
        chat_pairs.pop(otheruserid, None)

        onlineqq -= 2
    else:
        if userid in wait_ids:
            wait_ids.remove(userid)
            bot.reply_to(message, "<Вы вышли из списка ожидания>")
        else:
            bot.reply_to(message, "<У вас сейчас нет собеседника. /next чтобы найти>")


@bot.message_handler(commands=["giveuse"])
def activate(message):
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    userid = message.from_user.id
    otheruserid = chat_pairs.get(userid)

    print(str(userid) + " использует функцию /giveuse")

    debug_log(
        str(userid)
        + " (@"
        + str(message.from_user.username)
        + ")"
        + " использует функцию /giveuse"
    )

    if otheruserid:
        safe_send_message(
            otheruserid,
            "<Собеседник дал вам юз: @" + str(message.from_user.username) + " >",
        )
        bot.reply_to(message, "<Вы дали собеседнику свой юз>")
    else:
        bot.reply_to(message, "<У вас сейчас нет собеседника. /next чтобы найти>")


@bot.message_handler(commands=["kiss"])
def activate(message):
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    userid = message.from_user.id
    otheruserid = chat_pairs.get(userid)

    print(str(userid) + " использует функцию /kiss")

    debug_log(
        str(userid)
        + " (@"
        + str(message.from_user.username)
        + ")"
        + " использует функцию /kiss"
    )

    if otheruserid:
        safe_send_message(
            otheruserid,
            "<*Собеседник поцеловал вас* (/kiss) >",
        )
        bot.reply_to(message, "<*Вы поцеловали собеседника*>")
    else:
        bot.reply_to(message, "<У вас сейчас нет собеседника. /next чтобы найти>")


@bot.message_handler(commands=["online"])
def activate(message):
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    userid = message.from_user.id
    otheruserid = chat_pairs.get(userid)

    print(str(userid) + " использует функцию /online")

    debug_log(
        str(userid) + "(@" + str(message.from_user.username) + ")"
        " использует функцию /online"
    )

    global onlineqq

    onlineinbot = onlineqq

    if len(wait_ids) > 0:
        onlineinbot = onlineinbot + 1

    bot.reply_to(message, str(onlineinbot))


@bot.message_handler(commands=["numberguess"])
def activate(message):
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    userid = message.from_user.id
    otheruserid = chat_pairs.get(userid)

    print(str(userid) + " использует функцию /numberguess")

    debug_log(
        str(userid)
        + " (@"
        + str(message.from_user.username)
        + ")"
        + " использует функцию /numberguess"
    )

    if otheruserid:
        safe_send_message(
            otheruserid,
            "<Собеседник решил сыграть с вами в угадывание числа, он будет описывать число от 0 до 200 не называя его, отвечая можете задавать любой вопрос или писать число, без лишних символов и слов, когда ответ будет правильным вы выиграете>",
        )

        number = random.randint(0, 200)

        # Добавляем данные игры
        number_game_pairs[userid] = otheruserid  # ведущий -> игрок
        number_game_pairs[otheruserid] = userid  # игрок -> ведущий
        number_to_guess[otheruserid] = number  # у игрока есть число для угадывания

        bot.reply_to(
            message,
            "<Вы запустили игру угадай число с собеседником, описывайте число не называя его, пока собеседник не угадает, число: "
            + str(number)
            + " >",
        )
    else:
        bot.reply_to(message, "<У вас сейчас нет собеседника. /next чтобы найти>")


@bot.message_handler(commands=["admin"])
def activate(message):
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    userid = message.from_user.id

    debug_log(
        str(userid) + "(@" + str(message.from_user.username) + ")"
        " использует функцию /admin"
    )

    if message.from_user.id in admin_ids:
        global debug
        if message.from_user.id in get_console:
            get_console.remove(userid)
            safe_send_message(
                message.from_user.id,
                "Откладка админу "
                + str(userid)
                + " (@"
                + str(message.from_user.username)
                + ")"
                + " выключена.",
            )
        else:
            get_console.append(userid)
            safe_send_message(
                message.from_user.id,
                "Откладка админу "
                + str(userid)
                + " (@"
                + str(message.from_user.username)
                + ")"
                + " включена.",
            )
    else:
        safe_send_message(message.from_user.id, "У вас нет прав для этой команды")


@bot.message_handler(commands=["ban"])
def ban_command(message):
    # Проверка на бан
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    # Проверка прав администратора
    if message.from_user.id not in admin_ids:
        safe_send_message(message.from_user.id, "У вас нет прав для этой команды")
        return

    # Получаем ID пользователя из команды
    try:
        # Вариант 1: /ban 123456789
        command_parts = message.text.split()
        if len(command_parts) < 2:
            safe_send_message(message.from_user.id, "Использование: /ban <user_id>")
            return

        usertoban = int(command_parts[1])
        ban_user(usertoban)
        safe_send_message(
            message.from_user.id, f"Пользователь {usertoban} заблокирован"
        )

    except ValueError:
        safe_send_message(message.from_user.id, "Неверный ID пользователя")


@bot.message_handler(
    content_types=[
        "text",
        "photo",
        "video",
        "audio",
        "document",
        "sticker",
        "voice",
        "video_note",
        "animation",  # ← ВОТ ЭТО GIF
    ],
    func=lambda message: True,
)
def handle_message(message):
    if message.from_user.id in banned:
        safe_send_message(message.from_user.id, "<Вы были заблокированы в боте>")
        return

    # Проверяем, что это именно текстовое сообщение
    if message.content_type != "text":
        print("Полученно нетекстовое сообщение от: " + str(message.from_user.id))
        bot.reply_to(
            message,
            "Пока поддерживаются только текстовые сообщения, /giveuse чтобы быстро дать собеседнику свой юз и перейти в лс для обмена медиафайлами",
        )
        return

    userid = message.from_user.id
    otheruserid = chat_pairs.get(userid)

    # Проверяем, является ли пользователь игроком в игре "угадай число"
    if userid in number_game_pairs:
        # Это может быть либо ведущий, либо угадывающий
        # Проверяем, есть ли у пользователя число для угадывания (значит он угадывающий)
        if userid in number_to_guess:
            # Это угадывающий - проверяем его попытку
            if message.text.strip().isdigit():
                guess = int(message.text)
                correct_number = number_to_guess.get(userid)

                if correct_number is not None:
                    if guess == correct_number:
                        # Угадал правильно
                        bot.reply_to(message, "<Правильно! Вы угадали число!>")

                        # Отправляем сообщение ведущему
                        host_id = number_game_pairs.get(userid)
                        if host_id:
                            safe_send_message(
                                host_id,
                                f"<Собеседник угадал ваше число: {correct_number}!>",
                            )

                        # Очищаем игру
                        cleanup_number_game(userid)

                        # return  # Не пересылаем сообщение
                    else:
                        # Не угадал
                        bot.reply_to(message, "<Неправильно! Попробуйте еще раз.>")
                        # return  # Не пересылаем сообщение

    print(
        str(userid)
        + " (@"
        + str(message.from_user.username)
        + ")"
        + ": "
        + message.text
    )

    debug_log(
        str(userid)
        + " (@"
        + str(message.from_user.username)
        + ")"
        + ": "
        + message.text
    )

    if otheruserid:
        safe_send_message(otheruserid, message.text)
    else:
        bot.reply_to(message, "У вас сейчас нет собеседника. /next чтобы найти")


def connect():
    global onlineqq

    while True:
        time.sleep(0.0001)
        if len(wait_ids) > 1:
            selected = random.sample(wait_ids, 2)
            userid = selected[0]
            otheruserid = selected[1]

            wait_ids.remove(userid)
            wait_ids.remove(otheruserid)

            chat_pairs[userid] = otheruserid
            chat_pairs[otheruserid] = userid

            # Используем безопасную отправку
            success1 = safe_send_message(
                userid, "<Соединение прошло успешно, можно переписываться>"
            )
            success2 = safe_send_message(
                otheruserid, "<Соединение прошло успешно, можно переписываться>"
            )

            # Если хотя бы один заблокировал бота, пара будет автоматически очищена
            # функцией cleanup_blocked_user
            if success1 and success2:
                onlineqq += 2


def app_user(uid: int):
    uid = int(uid)
    if uid in banned:
        print(f"Пользователь {uid} уже в списке ожидания.")
        return

    wait_ids.append(uid)


def ban_user(uid: int):
    uid = int(uid)
    if uid in banned:
        print(f"Пользователь {uid} уже забанен.")
        return

    banned.add(uid)

    # Записываем в файл
    with open("banned-users.txt", "a") as f:
        f.write(str(uid) + "\n")

    # Если пользователь в очереди — убираем
    if uid in wait_ids:
        wait_ids.remove(uid)

    # Если пользователь с кем-то общается — разрываем пару
    if uid in chat_pairs:
        other = chat_pairs.get(uid)

        safe_send_message(uid, "<Вы были заблокированы в боте>")
        safe_send_message(other, "<Диалог прерван собеседником>")

        # удаляем пару
        chat_pairs.pop(uid, None)
        chat_pairs.pop(other, None)

        global onlineqq
        onlineqq -= 2

    print(f"Пользователь {uid} заблокирован.")


def offbot():
    print("\nОтключение... отправка уведомлений пользователям...")

    # 1. Сообщение всем, кто в диалоге
    notified = set()
    for uid, other in chat_pairs.items():
        if uid not in notified:
            safe_send_message(
                uid,
                "<Бот будет отключён/перезапущен через 30 секунд, успейте дать юз собеседнику (/giveuse)>",
            )
            notified.add(uid)

    # 2. Сообщение всем, кто в списке ожидания
    for uid in wait_ids:
        if uid not in notified:
            safe_send_message(
                uid,
                "<Бот будет отключён/перезапущен через 30 секунд, успейте дать юз собеседнику (/giveuse) если найдёте его>",
            )
            notified.add(uid)

    off = 32
    while off > 0:
        print("Выключение через... " + str(off))
        time.sleep(1)
        off = off - 1

    print("Выключение завершено.")
    os._exit(0)


def cmd():
    while True:
        cmdd = input()
        parts = cmdd.split()

        if len(parts) == 0:
            continue

        if parts[0] == "off":
            offbot()

        elif parts[0] == "ping":
            print("Коммандная строка работает.")

        elif parts[0] == "ban":
            if len(parts) < 2:
                print("Использование: ban <userid>")
            else:
                ban_user(parts[1])

        elif parts[0] == "app":
            if len(parts) < 2:
                print("Использование: app <userid>")
            else:
                app_user(parts[1])

        time.sleep(0.01)


# Запуск потока connect перед polling
threading.Thread(target=connect, daemon=True).start()

# Запуск коммандной строки
threading.Thread(target=cmd, daemon=False).start()

# Запуск бота
if __name__ == "__main__":
    print("Бот запущен...")
    bot.infinity_polling(skip_pending=True)
