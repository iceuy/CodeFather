import pandas as pd
import mysql.connector
from datetime import datetime

# ===============================
# 1) READ CSV FILE
# ===============================
file_path = "C:\\Users\\PC\\Downloads\\railway.csv"
df = pd.read_csv(file_path)

# ===============================
# 2) CLEANING DATA
# ===============================
df.columns = df.columns.str.strip()

def fix_date(x):
    try:
        return pd.to_datetime(x).date()
    except:
        return None

def fix_time(x):
    try:
        return pd.to_datetime(x).time()
    except:
        return None

df["Date of Purchase"] = df["Date of Purchase"].apply(fix_date)
df["Time of Purchase"] = df["Time of Purchase"].apply(fix_time)
df["Date of Journey"] = df["Date of Journey"].apply(fix_date)
df["Departure Time"] = df["Departure Time"].apply(fix_time)
df["Arrival Time"] = df["Arrival Time"].apply(fix_time)
df["Actual Arrival Time"] = df["Actual Arrival Time"].apply(fix_time)

df = df.where(pd.notnull(df), None)

# ===============================
# 3) CONNECT TO MYSQL
# ===============================
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="32381715055aA#" # ⚠️ ضع كلمة المرور
)
cursor = conn.cursor()

cursor.execute("CREATE DATABASE IF NOT EXISTS train_db;")
cursor.execute("USE train_db;")


# ===============================
# 4) LOAD DIM_STATION (الخطوة الأولى والأهم)
# ===============================
print("Loading Stations...")
# نجمع كل أسماء المحطات
all_stations = pd.concat([df["Departure Station"], df["Arrival Destination"]]).unique()
all_stations = [s for s in all_stations if s is not None]

for station in all_stations:
    cursor.execute("""
        INSERT IGNORE INTO dim_station (station_name)
        VALUES (%s)
    """, (station,))

# إنشاء قاموس المحطات: (الاسم -> ID)
# سنحتاجه لملء جدول الخطوط وجدول الحقائق
cursor.execute("SELECT station_name, station_id FROM dim_station")
station_lookup = {r[0]: r[1] for r in cursor.fetchall()}


# ===============================
# 5) LOAD DIM_RAILWAY_LINES (يعتمد على IDs المحطات)
# ===============================
print("Loading Railway Lines...")
# نستخرج الخطوط الفريدة
unique_lines = df[["Departure Station", "Arrival Destination"]].drop_duplicates()

for _, row in unique_lines.iterrows():
    # نحول أسماء المحطات إلى IDs باستخدام القاموس السابق
    dep_id = station_lookup.get(row["Departure Station"])
    arr_id = station_lookup.get(row["Arrival Destination"])
    
    if dep_id and arr_id:
        cursor.execute("""
            INSERT IGNORE INTO dim_railway_lines (departure_station_id, arrival_station_id)
            VALUES (%s, %s)
        """, (dep_id, arr_id))

# إنشاء قاموس الخطوط: ((Dep_ID, Arr_ID) -> Line_ID)
cursor.execute("SELECT line_id, departure_station_id, arrival_station_id FROM dim_railway_lines")
line_lookup = {
    (r[1], r[2]): r[0] for r in cursor.fetchall()
}


# ===============================
# 6) LOAD DIM_TICKET
# ===============================
print("Loading Tickets...")
dim_ticket = df[["Purchase Type", "Railcard", "Ticket Class", "Ticket Type"]].drop_duplicates()

for _, row in dim_ticket.iterrows():
    cursor.execute("""
        INSERT IGNORE INTO dim_ticket (purchase_type, railcard, ticket_class, ticket_type)
        VALUES (%s, %s, %s, %s)
    """, tuple(row))

cursor.execute("SELECT ticket_id, purchase_type, railcard, ticket_class, ticket_type FROM dim_ticket")
ticket_lookup = {(r[1], r[2], r[3], r[4]): r[0] for r in cursor.fetchall()}


# ===============================
# 7) LOAD DIM_DATE
# ===============================
print("Loading Dates...")
def load_date_dimension(date_col):
    dates = df[date_col].dropna().unique()
    for d in dates:
        key = int(d.strftime("%Y%m%d"))
        cursor.execute("""
            INSERT IGNORE INTO dim_date (date_key, full_date, year, month, day, weekday_name)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (key, d, d.year, d.month, d.day, d.strftime("%A")))

load_date_dimension("Date of Purchase")
load_date_dimension("Date of Journey")


# ===============================
# 8) LOAD FACT_JOURNEY
# ===============================
print("Loading Fact Table...")

for _, row in df.iterrows():
    
    # 1. مفاتيح التواريخ
    purchase_key = int(row["Date of Purchase"].strftime("%Y%m%d")) if row["Date of Purchase"] else None
    journey_key = int(row["Date of Journey"].strftime("%Y%m%d")) if row["Date of Journey"] else None

    # 2. مفتاح التذكرة
    ticket_id = ticket_lookup.get((
        row["Purchase Type"], row["Railcard"], row["Ticket Class"], row["Ticket Type"]
    ))

    # 3. مفتاح الخط (Complex Lookup)
    # أ) نحصل على ID محطة المغادرة والوصول من الأسماء
    dep_id_lookup = station_lookup.get(row["Departure Station"])
    arr_id_lookup = station_lookup.get(row["Arrival Destination"])
    
    # ب) نستخدم الـ IDs للحصول على line_id
    line_id = line_lookup.get((dep_id_lookup, arr_id_lookup))

    # 4. الإدخال
    cursor.execute("""
        INSERT INTO fact_journey
        (purchase_date_key, journey_date_key, ticket_id, line_id,
         payment_method, refund_request, reason_for_delay,
         time_of_purchase, departure_time, arrival_time, actual_arrival_time,
         price, journey_status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        purchase_key, journey_key, ticket_id, line_id,
        row["Payment Method"], row["Refund Request"], row["Reason for Delay"],
        row["Time of Purchase"], row["Departure Time"], row["Arrival Time"],
        row["Actual Arrival Time"], row["Price"], row["Journey Status"]
    ))

conn.commit()
conn.close()
print("✅ Done! Database Loaded with Normalized Station/Line Structure.")