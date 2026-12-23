import vk_api
from vk_api.bot_longpoll import VkBotEventType, VkBotLongPoll

from PERSONAL_DATA import GROUP_ID, VK_TOKEN
from bot.handlers import handle_message
from data import db_sessions
from services.tour_service import seed_tours_from_csv


def main():
    db_sessions.global_init("db/catch_the_tour.db")
    with db_sessions.create_session() as session:
        count = seed_tours_from_csv(session, "tours_data.csv")
        print(f"В базе данных доступно туров: {count}")

    vk_session = vk_api.VkApi(token=VK_TOKEN)
    vk = vk_session.get_api()
    longpoll = VkBotLongPoll(vk_session, GROUP_ID)

    print("VK-бот CatchTheTour запущен...")
    for event in longpoll.listen():
        if event.type == VkBotEventType.MESSAGE_NEW:
            handle_message(vk, event.object.message)


if __name__ == "__main__":
    main()
