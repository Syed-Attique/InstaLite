# Insta Lite

A lightweight, Flask-based social media web application.

## Features

- **User Authentication:** Secure registration, login, and logout.
- **Profiles:** Customizable user profiles with display names, bios, and profile pictures.
- **Social Graph:** Follow and unfollow users. View followers and who you are following.
- **Posts:** Create, edit, and delete your posts.
- **Interactions:** Like and comment on posts from other users.

## Tech Stack

- **Backend:** Python, Flask
- **Database:** SQLite, Flask-SQLAlchemy
- **Security:** Werkzeug for password hashing
- **Image Processing:** Pillow (PIL)

## Installation

1. **Clone or download the repository:**
   ```bash
   cd insta_lite
   ```

2. **Set up a virtual environment (optional but recommended):**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   Make sure you have the required packages installed.
   ```bash
   pip install Flask Flask-SQLAlchemy Werkzeug Pillow
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```
   The app will run locally in debug mode at `http://127.0.0.1:5000/`.

## Structure

- `app.py`: Main application logic, routing, and database models.
- `templates/`: HTML templates for rendering pages.
- `static/`: Static assets (e.g., CSS, uploaded profile pictures).
- `instance/`: Contains the SQLite database file (`app.db`).
