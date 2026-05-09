from logic import DB_Manager
from config import *
from telebot import TeleBot
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telebot import types

bot = TeleBot(token)
hideBoard = types.ReplyKeyboardRemove()

cancel_button = "Cancel 🚫"


def cansel(message):
    bot.send_message(message.chat.id, "To see the commands use - /info", reply_markup=hideBoard)


def no_projects(message):
    bot.send_message(message.chat.id, "For now you don't have projects!\nYou can add them with the command /new_project")


def gen_inline_markup(rows):
    markup = InlineKeyboardMarkup()
    markup.row_width = 1
    for row in rows:
        markup.add(InlineKeyboardButton(row, callback_data=row))
    return markup


def gen_markup(rows):
    markup = ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
    markup.row_width = 1
    for row in rows:
        markup.add(KeyboardButton(row))
    markup.add(KeyboardButton(cancel_button))
    return markup


attributes_of_projects = {
    'Project name': ["Enter new project name", "project_name"],
    "Description": ["Enter new project description", "description"],
    "Link": ["Enter new project link", "url"],
    "Status": ["Select new project status", "status_id"]
}


def info_project(message, user_id, project_name):
    info = manager.get_project_info(user_id, project_name)[0]
    skills = manager.get_project_skills(project_name)
    if not skills:
        skills = 'Skills not added yet'

    bot.send_message(
        message.chat.id,
        f"""Project name: {info[0]}
Description: {info[1]}
Link: {info[2]}
Status: {info[3]}
Skills: {skills}
"""
    )

@bot.message_handler(commands=['start'])
def start_command(message):
    markup = InlineKeyboardMarkup()

    markup.add(InlineKeyboardButton("ℹ️ Info", callback_data="info"))
    markup.add(InlineKeyboardButton("📁 Projects", callback_data="projects"))
    markup.add(InlineKeyboardButton("➕ New Project", callback_data="new_project"))

    bot.send_message(
        message.chat.id,
        "Hi!🖐️ I'm a bot🤖 that helps you manage your projects👌!",
        reply_markup=markup
    )

@bot.message_handler(commands=['info'])
def info(message):
    markup = InlineKeyboardMarkup()

    markup.add(InlineKeyboardButton("➕ New project", callback_data="new_project"))
    markup.add(InlineKeyboardButton("📁 Projects", callback_data="projects"))

    bot.send_message(
        message.chat.id,
        """
Here are the commands that can help you using me:

/new_project - ➕ Used to add a new project
/skills - ➿ Used to add skills to your project
/projects - 🧐 Used to view all projects
/delete - ❌ Used to delete a project
/update_projects - ⬆️ Used to update project information
""",
        reply_markup=markup
    )

@bot.message_handler(commands=['new_project'])
def addtask_command(message):
    bot.send_message(message.chat.id, "Insert the name of the project: ")
    bot.register_next_step_handler(message, name_project)


def name_project(message):
    name = message.text
    user_id = message.from_user.id
    data = [user_id, name]

    bot.send_message(message.chat.id, "Enter the link to the project")
    bot.register_next_step_handler(message, link_project, data=data)


def link_project(message, data):
    data.append(message.text)
    statuses = [x[0] for x in manager.get_statuses()]

    bot.send_message(
        message.chat.id,
        "Enter the current status of the project🤓",
        reply_markup=gen_markup(statuses)
    )

    bot.register_next_step_handler(message, callback_project, data=data, statuses=statuses)


def callback_project(message, data, statuses):
    status = message.text

    if status == cancel_button:
        cansel(message)
        return

    if status not in statuses:
        bot.send_message(
            message.chat.id,
            "You selected a status not in the list, try again!🫢",
            reply_markup=gen_markup(statuses)
        )
        bot.register_next_step_handler(message, callback_project, data=data, statuses=statuses)
        return

    status_id = manager.get_status_id(status)
    data.append(status_id)

    manager.insert_project([tuple(data)])
    bot.send_message(message.chat.id, "Project saved!✅")

@bot.message_handler(commands=['skills'])
def skill_handler(message):
    user_id = message.from_user.id
    projects = manager.get_projects(user_id)

    if projects:
        projects = [x[2] for x in projects]
        bot.send_message(
            message.chat.id,
            'Choose a project for which you want to select a skill',
            reply_markup=gen_markup(projects)
        )
        bot.register_next_step_handler(message, skill_project, projects=projects)
    else:
        no_projects(message)


def skill_project(message, projects):
    project_name = message.text

    if project_name == cancel_button:
        cansel(message)
        return

    if project_name not in projects:
        bot.send_message(
            message.chat.id,
            'No such project❌ try again!',
            reply_markup=gen_markup(projects)
        )
        bot.register_next_step_handler(message, skill_project, projects=projects)
        return

    skills = [x[1] for x in manager.get_skills()]
    bot.send_message(
        message.chat.id,
        'Choose a skill🧐',
        reply_markup=gen_markup(skills)
    )
    bot.register_next_step_handler(message, set_skill, project_name=project_name, skills=skills)


def set_skill(message, project_name, skills):
    skill = message.text
    user_id = message.from_user.id

    if skill == cancel_button:
        cansel(message)
        return

    if skill not in skills:
        bot.send_message(
            message.chat.id,
            'Wrong skill, try again!🤖',
            reply_markup=gen_markup(skills)
        )
        bot.register_next_step_handler(message, set_skill, project_name=project_name, skills=skills)
        return

    manager.insert_skill(user_id, project_name, skill)
    bot.send_message(message.chat.id, f'Skill {skill} added to project {project_name}')


@bot.message_handler(commands=['projects'])
def get_projects(message):
    user_id = message.from_user.id
    projects = manager.get_projects(user_id)

    if projects:
        text = "\n".join([f"Project name:{x[2]} \nLink:{x[4]}\n" for x in projects])
        bot.send_message(
            message.chat.id,
            text,
            reply_markup=gen_inline_markup([x[2] for x in projects])
        )
    else:
        no_projects(message)


@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):

    if call.data == "info":
        info(call.message)

    elif call.data == "projects":
        get_projects(call.message)

    elif call.data == "new_project":
        addtask_command(call.message)

    else:
        project_name = call.data
        info_project(call.message, call.from_user.id, project_name)


@bot.message_handler(func=lambda message: True)
def text_handler(message):
    user_id = message.from_user.id
    projects = [x[2] for x in manager.get_projects(user_id)]
    project = message.text

    if project in projects:
        info_project(message, user_id, project)
        return

    bot.reply_to(message, "You need help?")
    info(message)

if __name__ == '__main__':
    manager = DB_Manager(DATABASE)
    bot.infinity_polling()