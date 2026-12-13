import secrets
from flask import Flask
from flask import abort, redirect, render_template, request, session
import db
import config
import reviews
import users
import comments
import sqlite3

app = Flask(__name__)
app.secret_key = config.secret_key

def check_login():
    if "user_id" not in session:
        abort(403)

def check_csrf():
    if "csrf_token" not in request.form:
        abort(403)
    if request.form["csrf_token"] != session["csrf_token"]:
        abort(403)

@app.route("/")
def index():
    all_reviews =  reviews.get_reviews()
    return render_template("index.html", reviews=all_reviews)

@app.route("/user/<int:user_id>")
def show_user(user_id):
    user = users.get_user(user_id)
    if not user:
        abort(404)
    reviews = users.get_reviews(user_id)

    return render_template("show_user.html", user=user, reviews=reviews)

@app.route("/search")
def search():
    query = request.args.get("query")
    if query and len(query) > 100:
        abort(400)
    if query:
        results = reviews.find_reviews(query)
    else:
        query = ""
        results = []
    return render_template("search.html", query=query, results=results)

@app.route("/review/<int:review_id>")
def show_review(review_id):
    review = reviews.get_review(review_id)
    if not review:
        abort(404)
    classes = reviews.get_classes(review_id)
    review_comments = comments.get_comments(review_id)
    return render_template("show_review.html", review=review, classes=classes, comments=review_comments)

@app.route("/new_item")
def new_item():
    check_login()
    classes = reviews.get_all_classes()
    return render_template("new_item.html", classes=classes)

@app.route("/create_item", methods=["POST"])
def create_item():
    check_login()
    check_csrf()

    title = request.form["title"]
    if not title.strip() or len(title) > 100:
        abort(400)
    body = request.form["body"]
    if not body.strip() or len(body) > 5000:
        abort(400)
    user_id = session["user_id"]

    all_classes = reviews.get_all_classes()

    classes = []
    for entry in request.form.getlist("classes"):
        if entry:
            if ":" not in entry:
                abort(400)
            class_title, class_value = entry.split(":", 1)
            if class_title not in all_classes:
                abort(403)
            if class_value not in all_classes[class_title]:
                abort(403)
            classes.append((class_title, class_value))

    reviews.add_review(title, body, user_id, classes)

    return redirect("/")

@app.route("/edit_review/<int:review_id>")
def edit_review(review_id):
    check_login()
    review = reviews.get_review(review_id)
    if not review:
        abort(404)
    if review["user_id"] != session["user_id"]:
        abort(403)
    all_classes = reviews.get_all_classes()
    classes = {}
    for my_class in all_classes:
        classes[my_class] = ""
    for entry in reviews.get_classes(review_id):
        classes[entry["title"]] = entry["value"]

    return render_template("edit_review.html", review = review, classes=classes, all_classes=all_classes)

@app.route("/update_item", methods=["POST"])
def update_item():
    check_login()
    check_csrf()

    review_id = request.form["review_id"]
    review = reviews.get_review(review_id)
    if not review:
        abort(404)
    if review["user_id"] != session["user_id"]:
        abort(403)

    all_classes = reviews.get_all_classes()
    classes = []

    for entry in request.form.getlist("classes"):
        if entry:
            if ":" not in entry:
                abort(400)
            class_title, class_value = entry.split(":", 1)
            if class_title not in all_classes:
                abort(403)
            if class_value not in all_classes[class_title]:
                abort(403)
            classes.append((class_title, class_value))

    title = request.form["title"]
    if not title.strip() or len(title) > 100:
        abort(400)
    body = request.form["body"]
    if not body.strip() or len(body) > 5000:
        abort(400)

    reviews.update_review(review_id, title, body, classes)

    return redirect("/review/" + str(review_id))

@app.route("/remove_review/<int:review_id>", methods=["GET", "POST"])
def remove_review(review_id):
    check_login()
    review = reviews.get_review(review_id)
    if not review:
        abort(404)
    if review["user_id"] != session["user_id"]:
        abort(403)
                
    if request.method == "GET":
        return render_template("remove_review.html", review = review)

    if request.method == "POST":
        check_csrf()
        if "remove" in request.form:
            reviews.remove_review(review_id)
            return redirect("/")
        else:
            return redirect("/review/" + str(review_id))

@app.route("/create_comment", methods=["POST"])
def create_comment():
    check_login()
    check_csrf()
    review_id = request.form["review_id"]
    review = reviews.get_review(review_id)
    if not review:
        abort(404)

    content = request.form["content"]
    if not content.strip() or len(content) > 1000:
        abort(400)

    comments.add_comment(review_id, session["user_id"], content)
    return redirect("/review/" + str(review_id))

@app.route("/register")
def register():
    return render_template("register.html")

@app.route("/create", methods=["POST"])
def create():
    username = request.form["username"]
    password1 = request.form["password1"]
    password2 = request.form["password2"]
    if not username.strip() or len(username) > 20:
        return render_template("register.html",
                           error="Username must be 1-20 characters long")
    if len(password1) < 8:
        return render_template("register.html",
                           error="Password must be at least 8 characters long")
    if password1 != password2:
        return render_template("register.html", error="Passwords don't match")
    try:
        users.create_user(username, password1)
    except sqlite3.IntegrityError:
        return render_template("register.html", error="Account is already taken")
    
    return render_template("account_created.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")
        
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        
        user_id = users.check_login(username, password)
        if user_id:
            session["user_id"] = user_id
            session["username"] = username
            session["csrf_token"] = secrets.token_hex(16)
            return redirect("/")
        else:
            return "Incorrect username or password"

@app.route("/logout")
def logout():
    if "user_id" in session:
        del session["user_id"]
        del session["username"]
    return redirect("/")