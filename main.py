from telethon import TelegramClient, events, types
from telethon.extensions import markdown
from config import api_id, api_hash, my_id, annoy_id, bot_token, chat_id, phrase, start_for_annoyee, stop_for_annoyee, start_for_else, stop_for_else

import logging
import re

logging.basicConfig(format='[%(levelname) 5s/%(asctime)s] %(name)s: %(message)s', level=logging.WARNING) #not sure if I need this, but API guide said I do

bot = TelegramClient('bot', api_id, api_hash).start(bot_token=bot_token) #Telthon client for control bot

paused = False
annoy_un = ''

class CustomMarkdown:
    @staticmethod
    def parse(text):
        text, entities = markdown.parse(text)
        for i, e in enumerate(entities):
            if isinstance(e, types.MessageEntityTextUrl):
                if e.url == 'spoiler':
                    entities[i] = types.MessageEntitySpoiler(e.offset, e.length)
                elif e.url.startswith('emoji/'):
                    entities[i] = types.MessageEntityCustomEmoji(e.offset, e.length, int(e.url.split('/')[1]))
        return text, entities
    @staticmethod
    def unparse(text, entities):
        for i, e in enumerate(entities or []):
            if isinstance(e, types.MessageEntityCustomEmoji):
                entities[i] = types.MessageEntityTextUrl(e.offset, e.length, f'emoji/{e.document_id}')
            if isinstance(e, types.MessageEntitySpoiler):
                entities[i] = types.MessageEntityTextUrl(e.offset, e.length, 'spoiler')
        return markdown.unparse(text, entities)

bot.parse_mode = CustomMarkdown()

async def notify_unknown(author, chat, event):
    log = open('unknownchatslog.txt', mode = 'a', encoding = 'utf-8')

    log.write('\n\n\n' + str(event))
    log.write('\n\n' + str(author))

    if (isinstance(chat, types.Chat)) or isinstance(chat, types.Channel):
        await bot.send_message(my_id, 'New message \'' + event.message.message + '\' in chat \'' + chat.title + '\' by user @' + author.username)
        log.write('\n\n' + str(chat))
    else:
        await bot.send_message(my_id, 'New message \'' + event.message.message + '\' by user @' + author.username)
    log.close()

async def main():

    await bot.send_message(my_id, 'Started')
    print('Started')

@bot.on(events.NewMessage)
async def annoy(event):

    global paused
    global annoy_un
    
    author = await event.get_sender()
    chat = await event.get_chat()

    #print(event)
    #print(event.text)
    #print(chat.id)
    #print(author)
    #print(chat)
    #print(isinstance(chat, types.Chat))
    #print(isinstance(chat, types.Channel))

    if (not isinstance(chat, types.User)) and (not isinstance(chat, types.Chat)) and (not isinstance(chat, types.Channel)): #So we don't get error when trying to access User attributes with Channels which doesn't have it
        await notify_unknown(author, chat, event)
        return
    
    if not ((author.id == my_id) or (chat.id == chat_id)):
        await notify_unknown(author, chat, event)
        return
    
    #if event.forward is not None: #do not reply to forwarded messages
    #    return

    if (chat.id == my_id) and (event.raw_text == 'Упалъ?'): #To check if the thing is running
        await event.reply("Не упал")
        return

    plain_text = ""
    last_offset = 0

    if event.entities is not None:
        for entity in event.entities:
            # Check if the entity is a mention.
            if isinstance(entity, (types.MessageEntityMention, types.MessageEntityMentionName)):
                # Ignore the mention and append the text before it.
                plain_text += event.text[last_offset:entity.offset]
                last_offset = entity.offset + entity.length
        
        # Append any remaining text after the last mention.
        plain_text += event.text[last_offset:]
        plain_text = plain_text.strip()
    else:
        plain_text = event.raw_text

    if (chat.id == my_id) or event.mentioned:
        if author.id == annoy_id:
            start = start_for_annoyee
            stop = stop_for_annoyee
        else:
            start = start_for_else
            stop = stop_for_else

        if plain_text == stop:
            paused = True
            await event.reply("Чтобы возобновить, напишите мне " + start)
        elif plain_text == start:
            paused = False
            await event.reply("Чтобы прекратить, напишите мне " + stop)
        else:
            await event.reply("Чтобы прекратить, напишите мне " + stop + "\nЧтобы возобновить, напишите мне " + start)

    if author.id == annoy_id: #do not reply to annoyer messages
        return

    if paused:
        return

    if annoy_un == '':
        annoy_un = (await bot.get_entity(annoy_id)).username

    await bot.send_message(chat, '@' + annoy_un + ' ' + phrase)
        
with bot:
    bot.loop.run_until_complete(main())
    bot.run_until_disconnected()
