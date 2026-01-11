import pymysql

print("START")

conn = pymysql.connect(
    host="localhost",
    user="flaskuser",
    password="flask123",
    database="car_showroom"
)

print("CONNECTED")

conn.close()

