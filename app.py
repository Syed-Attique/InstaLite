from flask import Flask, render_template, request, session, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
from werkzeug.utils import secure_filename
from PIL import Image
import uuid


app = Flask(__name__)
app.secret_key = "dev-secret-key"

app.config["UPLOAD_FOLDER"] = "static/uploads/profile_pics"
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2MB limit


app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///app.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    
    display_name = db.Column(db.String(150))
    bio = db.Column(db.String(500))
    
    profile_image = db.Column(db.String(200), default="default.png")

    posts = db.relationship("Post", backref="author", cascade="all, delete")

    following = db.relationship(
        "Follow",
        foreign_keys="Follow.follower_id",
        backref="follower",
        cascade="all, delete"
    )

    followers = db.relationship(
        "Follow",
        foreign_keys="Follow.followed_id",
        backref="followed",
        cascade="all, delete"
    )

    def is_following(self, user):
        return Follow.query.filter_by(follower_id=self.id, followed_id=user.id).first() is not None


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    likes = db.relationship("Like", backref="post", cascade="all, delete")
    comments = db.relationship("Comment", backref="post", cascade="all, delete")


class Like(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey("post.id"), nullable=False)

    db.UniqueConstraint("user_id", "post_id")

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(500), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey("post.id"), nullable=False)

    user = db.relationship("User")

class Follow(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    follower_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    followed_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    db.UniqueConstraint("follower_id", "followed_id")
 

def save_profile_image(file):
    _, ext = os.path.splitext(file.filename)
    unique_name = f"{uuid.uuid4().hex}{ext}"

    filepath = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)

    image = Image.open(file)
    image = image.convert("RGB")
    image.thumbnail((300, 300))
    image.save(filepath)

    return unique_name

@app.route('/')
def index():
    posts = Post.query.order_by(Post.timestamp.desc()).all()
    user = None
    if "user_id" in session:
        user = User.query.get(session["user_id"])
    return render_template("index.html", posts=posts, user=user)

@app.route('/create_post', methods=['POST'])
def create_post():
    if "user_id" not in session:
        return redirect(url_for("login"))
    
    body = request.form.get("body")
    if body:
        post = Post(body=body, user_id=session["user_id"])
        db.session.add(post)
        db.session.commit()
    
    return redirect(url_for("index"))

@app.route("/login", methods=["GET", "POST"])
def login():
    message = None

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["username"] = user.username
            return redirect(url_for("index"))
        else:
            message = "Invalid username or password"

    return render_template("login.html", message=message)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/profile/<int:user_id>")
def profile(user_id):
    user = User.query.get_or_404(user_id)

    is_following = False
    if session.get("user_id"):
        is_following = Follow.query.filter_by(
            follower_id=session["user_id"],
            followed_id=user.id
        ).first() is not None

    return render_template(
        "profile.html",
        user=user,
        is_following=is_following
    )



@app.route("/edit_profile", methods=["GET", "POST"])
def edit_profile():
    if "user_id" not in session:
        return redirect(url_for("login"))

    user = User.query.get(session["user_id"])

    if request.method == "POST":
        user.display_name = request.form["display_name"]
        user.bio = request.form["bio"]

        file = request.files.get("profile_image")
        if file and file.filename != "":
            filename = save_profile_image(file)
            user.profile_image = filename

        db.session.commit()
        return redirect(url_for("profile", user_id=user.id))

    return render_template("edit_profile.html", user=user)


@app.route("/register", methods=["GET", "POST"])
def register():
    message = None

    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]

        hashed_password = generate_password_hash(password)

        new_user = User(
            username=username,
            email=email,
            password=hashed_password
        )

        db.session.add(new_user)
        db.session.commit()

        message = "Registration successful!"

    return render_template("register.html", message=message)

@app.route("/edit-post/<int:post_id>", methods=["GET", "POST"])
def edit_post(post_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    post = Post.query.get_or_404(post_id)

    # Authorization check
    if post.user_id != session["user_id"]:
        return redirect(url_for("index"))

    if request.method == "POST":
        post.body = request.form["body"]
        db.session.commit()
        return redirect(url_for("profile", user_id=session["user_id"]))

    return render_template("edit_post.html", post=post)

@app.route("/delete-post/<int:post_id>", methods=["POST"])
def delete_post(post_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    post = Post.query.get_or_404(post_id)

    # Authorization check
    if post.user_id != session["user_id"]:
        return redirect(url_for("index"))

    db.session.delete(post)
    db.session.commit()

    return redirect(url_for("profile", user_id=session["user_id"]))

@app.route("/like-post/<int:post_id>", methods=["POST"])
def like_post(post_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    existing_like = Like.query.filter_by(
        user_id=session["user_id"],
        post_id=post_id
    ).first()

    if existing_like:
        db.session.delete(existing_like)
    else:
        like = Like(user_id=session["user_id"], post_id=post_id)
        db.session.add(like)

    db.session.commit()
    return redirect(url_for("index"))

@app.route("/comment-post/<int:post_id>", methods=["POST"])
def comment_post(post_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    body = request.form["body"]

    if body.strip() == "":
        return redirect(url_for("index"))

    comment = Comment(
        body=body,
        user_id=session["user_id"],
        post_id=post_id
    )

    db.session.add(comment)
    db.session.commit()

    return redirect(url_for("index"))

@app.route("/follow/<int:user_id>", methods=["POST"])
def follow_user(user_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    user_to_follow = User.query.get_or_404(user_id)
    current_user_id = session["user_id"]

    if current_user_id == user_id:
        return redirect(request.referrer or url_for("index"))

    existing_follow = Follow.query.filter_by(
        follower_id=current_user_id,
        followed_id=user_id
    ).first()

    if existing_follow:
        db.session.delete(existing_follow)
    else:
        new_follow = Follow(follower_id=current_user_id, followed_id=user_id)
        db.session.add(new_follow)

    db.session.commit()
    return redirect(request.referrer or url_for("index"))

@app.route("/profile/<int:user_id>/followers")
def followers(user_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    user = User.query.get_or_404(user_id)
    return render_template("followers.html", user=user)

@app.route("/profile/<int:user_id>/following")
def following(user_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    user = User.query.get_or_404(user_id)
    return render_template("following.html", user=user)

@app.route("/remove_follower/<int:follower_id>", methods=["POST"])
def remove_follower(follower_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    
    # The current user (session['user_id']) is the one being followed
    # 'follower_id' is the user we want to remove from OUR followers list
    
    follow_record = Follow.query.filter_by(
        follower_id=follower_id,
        followed_id=session["user_id"] 
    ).first()

    if follow_record:
        db.session.delete(follow_record)
        db.session.commit()
    
    return redirect(url_for("followers", user_id=session["user_id"]))

if __name__ == "__main__":
    app.run(debug=True)