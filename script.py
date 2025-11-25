from telethon import TelegramClient, functions, types
import asyncio
import csv
import random
import time
import signal
import sys
import os


api_id = 22749274
api_hash = '734da4ba0c688ac7dee60fb32f38a7d5'
phone = '+79272503171'
id_my_chanel = -1003129576711

async def collect_single_group():
    client = TelegramClient('session', api_id, api_hash)
    await client.start(phone)

    members_data = []

    target_group = 'arbitrap2'

    try:
        group = await client.get_entity(target_group)
        print(f'Сбор участнников из {group.title}...')

        async for user in client.iter_participants(group):
            user_info = {
                'user_id': user.id,
                'username': user.username or 'Нету username',
                'first_name': user.first_name or '',
                'last_name': user.last_name or '',
            }
            members_data.append(user_info)
            print(f"ID: {user.id} | @{user.username} | {user.first_name}")

    except Exception as e:
        print(f'Ошибка: {e}')
    finally:
        await client.disconnect()

    if members_data:
        with open('Members_data.csv', 'w' , newline = '', encoding = 'utf-8') as file:
            writer = csv.DictWriter(file, fieldnames = members_data[0].keys())
            writer.writeheader()
            writer.writerows(members_data)

        print(f'Собрано {len(members_data)} пользователей')
    else:
        print('Не удалось собрать пользователей')

async def find_my_channels():
    """Показывает все каналы и группы куда вы вступили"""
    client = TelegramClient('session', api_id, api_hash)
    await client.start(phone)

    print("=== ВАШИ КАНАЛЫ И ГРУППЫ ===")

    channels_found = []
    async for dialog in client.iter_dialogs():
        if dialog.is_channel or dialog.is_group:
            channel_info = {
                'name': dialog.name,
                'id': dialog.id,
                'username': getattr(dialog.entity, 'username', 'НЕТ USERNAME'),
                'type': 'Канал' if dialog.is_channel else 'Группа'
            }
            channels_found.append(channel_info)

            print(f"{dialog.name}")
            print(f"  Тип: {'Канал' if dialog.is_channel else 'Группа'}")
            print(f"  ID: {dialog.id}")
            print(f"  Username: @{dialog.entity.username}" if dialog.entity.username else "  Username: НЕТ")
            print("-" * 40)

    await client.disconnect()
    return channels_found


async def safe_add_users():
    """Безопасное добавление с авто-сохранением прогресса"""

    client = TelegramClient('session', api_id, api_hash)
    await client.start(phone)

    print("🛡️  ЗАПУСК С АВТО-СОХРАНЕНИЕМ ПРОГРЕССА")

    PROGRESS_FILE = 'last_position.txt'

    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, 'r') as f:
            start_from = int(f.read().strip())
        print(f"🔄 ПРОДОЛЖАЕМ С ПОЗИЦИИ: {start_from}")
    else:
        start_from = 0
        print("🚀 НАЧИНАЕМ С НАЧАЛА")

    target_channel = id_my_chanel

    try:
        channel = await client.get_entity(target_channel)
        print(f"🎯 Целевой канал: {channel.title}")

        with open('Members_data.csv', 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            users_to_add = list(reader)

        print(f"📊 Всего пользователей: {len(users_to_add)}")
        print(f"🎯 Начинаем с: {start_from}")

        added_count = 0
        error_count = 0
        skip_count = 0

        for i in range(start_from, len(users_to_add)):
            user_data = users_to_add[i]

            try:
                user_id = int(user_data['user_id'])
                first_name = user_data.get('first_name', '')

                print(f"\n[{i + 1}/{len(users_to_add)}] Пытаемся добавить: {first_name}")

                await client(functions.channels.InviteToChannelRequest(
                    channel=channel,
                    users=[user_id]
                ))

                added_count += 1
                print(f"✅ УСПЕХ: {first_name}")

                with open(PROGRESS_FILE, 'w') as f:
                    f.write(str(i + 1))
                print(f"💾 Прогресс сохранен: {i + 1}/{len(users_to_add)}")

                delay = random.randint(120, 300)
                print(f"💤 Пауза {delay} секунд...")
                await asyncio.sleep(delay)

            except Exception as e:
                error_msg = str(e)
                if "USER_ALREADY_PARTICIPANT" in error_msg:
                    print(f"⏭️ Уже в канале: {first_name}")
                    skip_count += 1
                elif "USER_PRIVACY_RESTRICTED" in error_msg:
                    print(f"🚫 Приватный аккаунт: {first_name}")
                    skip_count += 1
                elif "FLOOD_WAIT" in error_msg:
                    with open(PROGRESS_FILE, 'w') as f:
                        f.write(str(i + 1))

                    if "A wait of" in error_msg:
                        try:
                            wait_time = int(error_msg.split("A wait of ")[1].split(" ")[0])
                            print(f"⏰ FLOOD BAN! Ждем {wait_time} секунд...")
                        except:
                            wait_time = 300
                    else:
                        wait_time = 300

                    print(f"⏰ FLOOD BAN! Ждем {wait_time} секунд ({wait_time // 60} минут)...")
                    await asyncio.sleep(wait_time)
                    continue
                elif "Too many requests" in error_msg:
                    with open(PROGRESS_FILE, 'w') as f:
                        f.write(str(i + 1))
                    wait_time = 1200
                    print(f"🛑 TOO MANY REQUESTS! Делаем перерыв {wait_time // 60} минут...")
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    print(f"❌ Ошибка: {error_msg}")
                    error_count += 1
                    await asyncio.sleep(30)

                with open(PROGRESS_FILE, 'w') as f:
                    f.write(str(i + 1))

        print(f"\n🎉 ВСЕ ПОЛЬЗОВАТЕЛИ ОБРАБОТАНЫ!")
        if os.path.exists(PROGRESS_FILE):
            os.remove(PROGRESS_FILE)

    except Exception as e:
        print(f"💥 Ошибка: {e}")
    finally:
        await client.disconnect()


asyncio.run(safe_add_users())
