import streamlit as st
import datetime
import sqlite3
import pandas as pd
import os

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="Журнал запаривания чая 2027",
    page_icon="🍵",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- DATABASE SETUP ---
DB_FILE = "tea_journal.db"

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    # Only initialize if the database is newly created or tables don't exist
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS schedule (
        date TEXT PRIMARY KEY,
        weekday TEXT,
        status_day TEXT,
        duty_person TEXT,
        is_done INTEGER DEFAULT 0,
        done_time TEXT
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ratings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT,
        voter_name TEXT,
        score INTEGER,
        comment TEXT,
        timestamp TEXT
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS swaps (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date_1 TEXT,
        date_2 TEXT,
        teacher_1 TEXT,
        teacher_2 TEXT,
        status TEXT DEFAULT 'pending'
    )
    """)
    
    # Populate schedule for 2027 if empty
    cursor.execute("SELECT COUNT(*) as count FROM schedule")
    if cursor.fetchone()['count'] == 0:
        populate_schedule_2027(cursor)
        
    conn.commit()
    conn.close()

def populate_schedule_2027(cursor):
    # Russian holidays in 2027
    holidays_2027 = {
        datetime.date(2027, 1, 1): "Новый год",
        datetime.date(2027, 1, 2): "Новогодние каникулы",
        datetime.date(2027, 1, 3): "Новогодние каникулы",
        datetime.date(2027, 1, 4): "Новогодние каникулы",
        datetime.date(2027, 1, 5): "Новогодние каникулы",
        datetime.date(2027, 1, 6): "Новогодние каникулы",
        datetime.date(2027, 1, 7): "Рождество Христово",
        datetime.date(2027, 1, 8): "Новогодние каникулы",
        datetime.date(2027, 2, 22): "Перенос выходного (с 20.02)",
        datetime.date(2027, 2, 23): "День защитника Отечества",
        datetime.date(2027, 3, 8): "Международный женский день",
        datetime.date(2027, 5, 3): "Перенос выходного (с 01.05)",
        datetime.date(2027, 5, 10): "Перенос выходного (с 09.05)",
        datetime.date(2027, 6, 14): "Перенос выходного (с 12.06)",
        datetime.date(2027, 11, 4): "День народного единства",
        datetime.date(2027, 11, 5): "Перенос выходного (с 02.01)",
        datetime.date(2027, 12, 31): "Перенос выходного (с 03.01)"
    }
    
    working_saturdays = {datetime.date(2027, 2, 20)}
    ru_weekdays = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
    
    # Compute working days
    working_days = []
    current = datetime.date(2027, 1, 1)
    while current <= datetime.date(2027, 12, 31):
        weekday = current.weekday()
        if current in working_saturdays:
            working_days.append(current)
        elif weekday in [5, 6]:
            pass
        elif current in holidays_2027:
            pass
        else:
            working_days.append(current)
        current += datetime.timedelta(days=1)
        
    # Queue-based rotation
    queue = ["Иван Викторович", "Юлия Олеговна", "Вадим Дмитриевич"]
    duty_assignment = {}
    
    for d in working_days:
        if d == datetime.date(2027, 2, 20):
            available = ["Иван Викторович", "Юлия Олеговна", "Вадим Дмитриевич"]
        else:
            wd = d.weekday()
            if wd in [0, 2, 4]:
                available = ["Иван Викторович", "Юлия Олеговна", "Вадим Дмитриевич"]
            elif wd in [1, 3]:
                available = ["Иван Викторович", "Юлия Олеговна"]
            else:
                available = []
                
        assigned_teacher = None
        for t in queue:
            if t in available:
                assigned_teacher = t
                break
                
        if assigned_teacher:
            duty_assignment[d] = assigned_teacher
            queue.remove(assigned_teacher)
            queue.append(assigned_teacher)
            
    # Write to database
    current = datetime.date(2027, 1, 1)
    while current <= datetime.date(2027, 12, 31):
        date_str = current.strftime("%Y-%m-%d")
        wd_idx = current.weekday()
        wd_str = ru_weekdays[wd_idx]
        
        is_working_sat = (current in working_saturdays)
        is_weekend = (wd_idx in [5, 6]) and not is_working_sat
        is_holiday = (current in holidays_2027)
        
        if is_holiday:
            status_day = holidays_2027[current]
            duty_person = "—"
        elif is_weekend:
            status_day = "Выходной день"
            duty_person = "—"
        elif is_working_sat:
            status_day = "Рабочая суббота (за 22.02)"
            duty_person = duty_assignment.get(current, "Не назначен")
        else:
            status_day = "Рабочий день"
            duty_person = duty_assignment.get(current, "Не назначен")
            
        cursor.execute(
            "INSERT INTO schedule (date, weekday, status_day, duty_person) VALUES (?, ?, ?, ?)",
            (date_str, wd_str, status_day, duty_person)
        )
        current += datetime.timedelta(days=1)

# Initialize DB
init_db()

# --- HELPER FUNCTIONS ---
def get_today_duty(conn, date_str):
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM schedule WHERE date = ?", (date_str,))
    return cursor.fetchone()

def mark_as_done(date_str):
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    cursor.execute("UPDATE schedule SET is_done = 1, done_time = ? WHERE date = ?", (now_str, date_str))
    conn.commit()
    conn.close()

def add_rating(date_str, voter, score, comment):
    conn = get_db_connection()
    cursor = conn.cursor()
    now_str = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    cursor.execute(
        "INSERT INTO ratings (date, voter_name, score, comment, timestamp) VALUES (?, ?, ?, ?, ?)",
        (date_str, voter, score, comment, now_str)
    )
    conn.commit()
    conn.close()

# --- STYLING ---
st.markdown("""
<style>
    .main-title {
        color: #2E5B1C;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        text-align: center;
        font-weight: bold;
        margin-bottom: 5px;
    }
    .subtitle {
        color: #555555;
        text-align: center;
        font-style: italic;
        margin-bottom: 25px;
    }
    .card-today {
        background-color: #E2EFDA;
        border: 2px solid #2E5B1C;
        border-radius: 15px;
        padding: 25px;
        text-align: center;
        box-shadow: 2px 2px 10px rgba(0,0,0,0.1);
        margin-bottom: 20px;
    }
    .card-holiday {
        background-color: #FFEBEE;
        border: 2px solid #C62828;
        border-radius: 15px;
        padding: 25px;
        text-align: center;
        box-shadow: 2px 2px 10px rgba(0,0,0,0.1);
        margin-bottom: 20px;
    }
    .leader-box {
        background-color: #F9F9F9;
        border-radius: 10px;
        padding: 15px;
        border-left: 5px solid #2E5B1C;
        margin-bottom: 10px;
    }
</style>
""", unsafe_allow_index=True)

# --- HEADER ---
st.markdown("<h1 class='main-title'>🍵 Журнал запаривания чая — Физруки 2027</h1>", unsafe_allow_index=True)
st.markdown("<p class='subtitle'>Интерактивное приложение для дежурств, голосования и оценки качества заварки</p>", unsafe_allow_index=True)

# --- SIDEBAR NAV ---
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/924/924514.png", width=100)
st.sidebar.title("Навигация")
page = st.sidebar.radio(
    "Перейти к разделу:",
    ["🏠 Главный экран", "📅 Календарь на 2027 год", "⭐ Голосование и Рейтинг", "🔄 Обмен сменами"]
)

# Use current 2026/2027 simulation helper
# Since today is Dec 30, 2026 in the system, let's allow user to simulate different dates so they can test the app!
st.sidebar.subheader("📅 Симуляция даты")
simulated_today = st.sidebar.date_input(
    "Текущая дата приложения:",
    datetime.date(2027, 1, 11) # Set default to the first working day of 2027 for easy testing
)
sim_date_str = simulated_today.strftime("%Y-%m-%d")

# --- DATABASE WORK ---
conn = get_db_connection()

# --- PAGE 1: MAIN BOARD ---
if page == "🏠 Главный экран":
    st.header("📌 Сегодня на дежурстве")
    
    # Fetch today's duty
    today_row = get_today_duty(conn, sim_date_str)
    
    if today_row:
        date_formatted = simulated_today.strftime("%d.%m.%Y")
        weekday_name = today_row['weekday']
        status = today_row['status_day']
        duty = today_row['duty_person']
        is_done = today_row['is_done']
        done_time = today_row['done_time']
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            if duty == "—":
                # Weekend or Holiday
                st.markdown(f"""
                <div class='card-holiday'>
                    <h2>🎉 {date_formatted} ({weekday_name})</h2>
                    <h3 style='color: #C62828;'>{status}</h3>
                    <p style='font-size: 1.2rem;'>Сегодня дежурств нет! Заслуженный отдых.</p>
                </div>
                """, unsafe_allow_index=True)
            else:
                # Working day
                status_label = "✅ ЧАЙ ЗАВАРЕН!" if is_done else "⏳ ЧАЙ ЕЩЕ НЕ ЗАВАРЕН"
                status_color = "#2E5B1C" if is_done else "#D32F2F"
                
                st.markdown(f"""
                <div class='card-today'>
                    <h2>📅 {date_formatted} ({weekday_name})</h2>
                    <h1 style='color: #2E5B1C; margin: 15px 0;'>🙋‍♂️ {duty}</h1>
                    <h4 style='color: {status_color}; font-weight: bold;'>{status_label}</h4>
                    {f"<p style='color: gray; font-style: italic;'>Отметка поставлена в: {done_time}</p>" if is_done else ""}
                </div>
                """, unsafe_allow_index=True)
                
                if not is_done:
                    if st.button("🍵 ОТМЕТИТЬ: Чай успешно заварен!", type="primary", use_container_width=True):
                        mark_as_done(sim_date_str)
                        st.success("Отметка о заваривании чая успешно внесена!")
                        st.rerun()
                else:
                    st.balloons()
                    st.success("Отличная работа! Чай готов, все физруки довольны. Переходите во вкладку 'Голосование', чтобы оценить заварку!")
        
        with col2:
            st.subheader("📋 Сводка на сегодня")
            st.write(f"**Статус дня:** {status}")
            st.write(f"**Дежурный:** {duty}")
            
            st.info("""
            **Как пользоваться ссылкой:**
            Отправьте ссылку на приложение коллегам. Каждый из них сможет выбрать симуляцию сегодняшней даты, отметить выполнение своего дежурства или оставить отзыв о заваренном чае во вкладке справа!
            """)
            
            # Quick instructions
            st.markdown("### 🛠 Инструкция дежурного:")
            st.markdown("1. Прийти в тренерскую за 15 минут до перемены.\n"
                        "2. Сполоснуть чайник кипятком.\n"
                        "3. Засыпать любимый чай коллег.\n"
                        "4. Нажать кнопку **'Отметить'** на этом экране!")

    else:
        st.error("Информация на выбранную дату не найдена в базе данных.")

# --- PAGE 2: FULL CALENDAR ---
elif page == "📅 Календарь на 2027 год":
    st.header("📅 Весь журнал дежурств на 2027 год")
    
    # Filter by month
    ru_months_eng = {
        "Январь": 1, "Февраль": 2, "Март": 3, "Апрель": 4, "Май": 5, "Июнь": 6,
        "Июль": 7, "Август": 8, "Сентябрь": 9, "Октябрь": 10, "Ноябрь": 11, "Декабрь": 12
    }
    
    col_m, col_f = st.columns([1, 1])
    with col_m:
        selected_month_name = st.selectbox("Выберите месяц:", list(ru_months_eng.keys()))
        selected_month_num = ru_months_eng[selected_month_name]
    
    with col_f:
        teacher_filter = st.multiselect("Фильтр по дежурному:", ["Иван Викторович", "Юлия Олеговна", "Вадим Дмитриевич"])

    # Load schedule from DB
    cursor = conn.cursor()
    cursor.execute("SELECT date, weekday, status_day, duty_person, is_done, done_time FROM schedule")
    rows = cursor.fetchall()
    
    data = []
    for r in rows:
        d_val = datetime.datetime.strptime(r['date'], "%Y-%m-%d").date()
        if d_val.month == selected_month_num:
            data.append({
                "Дата": d_val.strftime("%d.%m.%Y"),
                "День недели": r['weekday'],
                "Статус дня": r['status_day'],
                "Дежурный по чаю": r['duty_person'],
                "Чай заварен": "✅ Да" if r['is_done'] else ("—" if r['duty_person'] == "—" else "❌ Нет"),
                "Время отметки": r['done_time'] if r['done_time'] else ""
            })
            
    df = pd.DataFrame(data)
    
    # Apply teacher filter if selected
    if teacher_filter:
        df = df[df["Дежурный по чаю"].isin(teacher_filter)]
        
    if not df.empty:
        # Style table
        def highlight_days(row):
            styles = [''] * len(row)
            if row["Статус дня"] != "Рабочий день" and "Рабочая" not in row["Статус дня"]:
                return ['background-color: #FFEBEE'] * len(row) # Holiday/Weekend
            if row["Чай заварен"] == "✅ Да":
                return ['background-color: #E2EFDA'] * len(row) # Completed
            return styles
            
        st.dataframe(df, use_container_width=True, height=500)
    else:
        st.warning("Нет записей, удовлетворяющих фильтру.")

# --- PAGE 3: RATINGS AND VOTING ---
elif page == "⭐ Голосование и Рейтинг":
    st.header("⭐ Голосование за качество чая")
    
    st.write("Коллеги могут оценить чай, заваренный сегодня дежурным, проголосовав и поставив оценку. Это мотивирует физруков заваривать чай еще вкуснее!")
    
    today_row = get_today_duty(conn, sim_date_str)
    
    if today_row and today_row['duty_person'] != "—":
        duty_person = today_row['duty_person']
        st.subheader(f"Голосование за чай от {duty_person} на дату {simulated_today.strftime('%d.%m.%Y')}")
        
        with st.form("rating_form", clear_on_submit=True):
            voter = st.text_input("Ваше имя (или анонимно):", value="Анонимный физрук")
            score = st.slider("Оцените вкус чая (звёзды):", 1, 5, 5)
            comment = st.text_area("Ваш отзыв (например: 'Пуэр взбодрил перед уроком!' или 'Немного остыл'):")
            
            submitted = st.form_submit_match = st.form_submit_button("🔥 Проголосовать (Оставить отзыв)", type="primary")
            if submitted:
                if voter.strip() == "":
                    voter = "Анонимный физрук"
                add_rating(sim_date_str, voter, score, comment)
                st.success("Спасибо за ваш голос! Оценка учтена.")
                st.rerun()
    else:
        st.info("Сегодня выходной или праздничный день, голосование за чай недоступно.")
        
    st.markdown("---")
    st.subheader("🏆 Лидерборд: Лучший заварщик чая 2027")
    
    # Calculate average rating for each teacher
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.duty_person, AVG(r.score) as avg_score, COUNT(r.id) as vote_count
        FROM ratings r
        JOIN schedule s ON r.date = s.date
        WHERE s.duty_person != '—'
        GROUP BY s.duty_person
        ORDER BY avg_score DESC
    """)
    leaders = cursor.fetchall()
    
    if leaders:
        cols = st.columns(len(leaders))
        medals = ["🥇", "🥈", "🥉"]
        for idx, leader in enumerate(leaders):
            with cols[idx]:
                medal = medals[idx] if idx < 3 else "🎖"
                st.markdown(f"""
                <div class='leader-box'>
                    <h3 style='margin: 0;'>{medal} {leader['duty_person']}</h3>
                    <h2 style='color: #2E5B1C; margin: 10px 0;'>⭐ {leader['avg_score']:.2f} / 5</h2>
                    <p style='color: gray; margin: 0;'>Всего голосов: {leader['vote_count']}</p>
                </div>
                """, unsafe_allow_index=True)
    else:
        st.write("Голосов пока нет. Будьте первым, кто проголосует!")
        
    st.markdown("### 💬 Последние отзывы коллег")
    cursor.execute("""
        SELECT r.date, s.duty_person, r.voter_name, r.score, r.comment, r.timestamp
        FROM ratings r
        JOIN schedule s ON r.date = s.date
        ORDER BY r.id DESC LIMIT 10
    """)
    recent_ratings = cursor.fetchall()
    
    for rating in recent_ratings:
        st.markdown(f"**{rating['voter_name']}** оценил чай от **{rating['duty_person']}** на **{rating['score']}⭐** ({rating['date']})")
        if rating['comment']:
            st.markdown(f"> *\"{rating['comment']}\"*")
        st.caption(f"Добавлено: {rating['timestamp']}")
        st.markdown("---")

# --- PAGE 4: SWAPS ---
elif page == "🔄 Обмен сменами":
    st.header("🔄 Обмен дежурствами")
    st.write("Если вы не можете дежурить в свой день, вы можете предложить обмен коллеге. Коллега перейдет по вашей ссылке и проголосует 'Согласен', после чего график автоматически обновится!")
    
    col_req, col_list = st.columns([1, 1])
    
    with col_req:
        st.subheader("➕ Создать запрос на обмен")
        
        # Dropdown of working dates
        cursor = conn.cursor()
        cursor.execute("SELECT date, duty_person FROM schedule WHERE duty_person != '—' AND date >= ?", (sim_date_str,))
        future_duties = cursor.fetchall()
        
        if future_duties:
            date_options = [f"{r['date']} ({r['duty_person']})" for r in future_duties]
            
            selected_duty_1 = st.selectbox("Ваша дата дежурства:", date_options, key="swap_d1")
            selected_duty_2 = st.selectbox("Дата коллеги, с которой хотите поменяться:", date_options, key="swap_d2")
            
            if st.button("📨 Отправить запрос на обмен (Голосование)", use_container_width=True):
                d1 = selected_duty_1.split(" ")[0]
                d2 = selected_duty_2.split(" ")[0]
                
                # Fetch teachers
                cursor.execute("SELECT duty_person FROM schedule WHERE date = ?", (d1,))
                t1 = cursor.fetchone()['duty_person']
                cursor.execute("SELECT duty_person FROM schedule WHERE date = ?", (d2,))
                t2 = cursor.fetchone()['duty_person']
                
                if d1 == d2:
                    st.error("Нельзя поменять день сам на себя!")
                elif t1 == t2:
                    st.error("Обе даты принадлежат одному и тому же преподавателю.")
                else:
                    cursor.execute(
                        "INSERT INTO swaps (date_1, date_2, teacher_1, teacher_2, status) VALUES (?, ?, ?, ?, 'pending')",
                        (d1, d2, t1, t2)
                    )
                    conn.commit()
                    st.success(f"Запрос создан! Попросите {t2} зайти на эту страницу и проголосовать за принятие обмена.")
                    st.rerun()
        else:
            st.info("Нет будущих дежурств для обмена.")
            
    with col_list:
        st.subheader("🗳 Активные голосования за обмены")
        
        cursor.execute("SELECT id, date_1, date_2, teacher_1, teacher_2, status FROM swaps WHERE status = 'pending'")
        pending_swaps = cursor.fetchall()
        
        if pending_swaps:
            for swap in pending_swaps:
                st.info(f"**Обмен:** {swap['teacher_1']} ({swap['date_1']}) 🔄 {swap['teacher_2']} ({swap['date_2']})")
                
                col_yes, col_no = st.columns(2)
                with col_yes:
                    if st.button(f"👍 Согласен ({swap['teacher_2']})", key=f"yes_{swap['id']}"):
                        # Execute swap in DB!
                        cursor.execute("UPDATE schedule SET duty_person = ? WHERE date = ?", (swap['teacher_2'], swap['date_1']))
                        cursor.execute("UPDATE schedule SET duty_person = ? WHERE date = ?", (swap['teacher_1'], swap['date_2']))
                        cursor.execute("UPDATE swaps SET status = 'approved' WHERE id = ?", (swap['id'],))
                        conn.commit()
                        st.success("Обмен успешно согласован! График обновлен.")
                        st.rerun()
                with col_no:
                    if st.button(f"👎 Отклонить", key=f"no_{swap['id']}"):
                        cursor.execute("UPDATE swaps SET status = 'rejected' WHERE id = ?", (swap['id'],))
                        conn.commit()
                        st.warning("Обмен отклонен.")
                        st.rerun()
        else:
            st.write("На данный момент активных запросов на обмен нет.")

# Close connection at the end
conn.close()
