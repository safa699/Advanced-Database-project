from flask import Flask, render_template, request, redirect, session
from pymongo import MongoClient
from bson.objectid import ObjectId

app = Flask(__name__)
app.secret_key = "foodproject"

client = MongoClient("mongodb://localhost:27017/")
db = client["food_db"]

customers = db["customers"]
food_items = db["food_items"]
orders = db["orders"]


# ================= INIT FOOD =================
def init_db():
    if food_items.count_documents({}) == 0:
        food_items.insert_many([
            {"name": "Pizza", "price": 1200},
            {"name": "Burger", "price": 500},
            {"name": "Biryani", "price": 350},
            {"name": "Pasta", "price": 800},
            {"name": "Cold Drink", "price": 150}
        ])


init_db()


# ================= HOME =================
@app.route("/")
def home():
    return render_template("index.html")


# ================= REGISTER =================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        customers.insert_one({
            "fullname": request.form["fullname"],
            "email": request.form["email"],
            "password": request.form["password"],
            "role": "customer"
        })

        return redirect("/login")

    return render_template("register.html")


# ================= LOGIN =================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        user = customers.find_one({
            "email": request.form["email"],
            "password": request.form["password"]
        })

        if user:

            session["user"] = user["fullname"]

            # SAFE CHECK
            role = user.get("role", "customer")

            session["role"] = role

            if role == "manager":
                return redirect("/admin_dashboard")

            else:
                return redirect("/dashboard")

        else:
            return "Invalid Login"
    return render_template("login.html")


# ================= CUSTOMER DASHBOARD =================
@app.route("/dashboard")
def dashboard():

    if session.get("role") != "customer":
        return redirect("/login")

    return render_template("dashboard.html", name=session["user"])


# ================= ADMIN DASHBOARD =================
@app.route("/admin_dashboard")
def admin_dashboard():

    if session.get("role") != "manager":
        return redirect("/login")

    data = list(orders.find())

    return render_template("admin_dashboard.html", orders=data)


# ================= MENU =================
@app.route("/menu")
def menu():
    foods = list(food_items.find())
    return render_template("menu.html", foods=foods)


# ================= ORDER =================
@app.route("/order/<id>")
def order(id):

    if session.get("role") != "customer":
        return redirect("/login")

    food = food_items.find_one({"_id": ObjectId(id)})

    orders.insert_one({
        "customer": session["user"],
        "food": food["name"],
        "price": food["price"]
    })

    return redirect("/orders")


# ================= VIEW ORDERS =================
@app.route("/orders")
def view_orders():

    if session.get("role") != "customer":
        return redirect("/login")

    data = list(orders.find())

    total = sum(item["price"] for item in data)

    return render_template("orders.html", orders=data, total=total)


# ================= EDIT ORDER =================
@app.route("/edit_order/<id>", methods=["GET", "POST"])
def edit_order(id):

    if session.get("role") != "customer":
        return redirect("/login")

    order = orders.find_one({"_id": ObjectId(id)})

    if request.method == "POST":

        new_food = request.form["food"]

        food = food_items.find_one({"name": new_food})

        if food:

            orders.update_one(
                {"_id": ObjectId(id)},
                {"$set": {
                    "food": food["name"],
                    "price": food["price"]
                }}
            )

        return redirect("/orders")

    return render_template("edit_order.html", order=order)


# ================= DELETE ORDER =================
@app.route("/delete_order/<id>")
def delete_order(id):

    if session.get("role") != "customer":
        return redirect("/login")

    orders.delete_one({"_id": ObjectId(id)})

    return redirect("/orders")


# ================= LOGOUT =================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)