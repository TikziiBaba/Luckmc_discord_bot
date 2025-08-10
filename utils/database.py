import sqlite3

def setup_database():
    """
    Veritabanı dosyasını oluşturur ve bot için gerekli tüm tabloların
    mevcut olduğundan emin olur. Bot her başladığında çalıştırılmalıdır.
    """
    
    db = sqlite3.connect("luckmc_bot.db")
    cursor = db.cursor()
    
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS giveaways (
        message_id INTEGER PRIMARY KEY, 
        channel_id INTEGER NOT NULL, 
        guild_id INTEGER NOT NULL,
        end_time TIMESTAMP NOT NULL, 
        prize TEXT NOT NULL, 
        winner_count INTEGER NOT NULL, 
        is_active BOOLEAN NOT NULL
    )""")
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS participants (
        id INTEGER PRIMARY KEY AUTOINCREMENT, 
        giveaway_id INTEGER NOT NULL, 
        user_id INTEGER NOT NULL,
        FOREIGN KEY (giveaway_id) REFERENCES giveaways (message_id)
    )""")
    
   
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS warnings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        guild_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        moderator_id INTEGER NOT NULL,
        reason TEXT NOT NULL,
        timestamp TIMESTAMP NOT NULL
    )""")

    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS profiles (
        user_id INTEGER NOT NULL,
        guild_id INTEGER NOT NULL,
        about_me TEXT,
        favorite_game TEXT,
        PRIMARY KEY (user_id, guild_id)
    )""")

   
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS events (
        message_id INTEGER PRIMARY KEY,
        channel_id INTEGER NOT NULL,
        guild_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        event_time TIMESTAMP NOT NULL,
        creator_id INTEGER NOT NULL
    )""")
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS event_participants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER NOT NULL, 
        user_id INTEGER NOT NULL,
        status TEXT NOT NULL, -- 'attending', 'maybe', 'not_attending'
        FOREIGN KEY (event_id) REFERENCES events (message_id),
        UNIQUE(event_id, user_id)
    )""")

    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS faq (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        guild_id INTEGER NOT NULL,
        question TEXT NOT NULL UNIQUE,
        answer TEXT NOT NULL
    )""")
    
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS blacklist (
        user_id INTEGER PRIMARY KEY,
        reason TEXT,
        moderator_id INTEGER NOT NULL,
        timestamp TIMESTAMP NOT NULL
    )""")

    
   
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS moderation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        guild_id INTEGER NOT NULL,
        moderator_id INTEGER NOT NULL,
        target_user_id INTEGER NOT NULL,
        action TEXT NOT NULL, -- 'mute', 'ban', 'unban', 'yetkili_al' vb.
        reason TEXT,
        duration TEXT, -- Sadece mute için
        timestamp TIMESTAMP NOT NULL
    )""")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS web_commands (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        command_str TEXT NOT NULL,
        response TEXT,
        is_executed BOOLEAN NOT NULL DEFAULT 0,
        timestamp TIMESTAMP NOT NULL
    )""")

    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        guild_id INTEGER NOT NULL,
        channel_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        username TEXT NOT NULL,
        message_content TEXT,
        timestamp TIMESTAMP NOT NULL
    )""")
    
    
    db.commit()
    db.close()
    
    print("Veritabanı ve tüm tablolar başarıyla kuruldu veya güncellendi.")