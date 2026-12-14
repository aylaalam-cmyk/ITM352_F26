# Ass4: K-pop MBTI Match

## Project overview

This project is a Flask web app where users register, answer a personality quiz, see an MBTI-style result and a K-pop idol match, and play a small runner game. Quiz answers are summarized into four preferences; the app then finds an exact idol type or the closest available match.

## How the code uses course topics

- **Input and output / web pages:** HTML forms in `templates/` collect registration, login, and quiz answers. Flask routes in `web_app.py` and `auth.py` process them and render pages with results or validation messages.
- **Application and logic:** Flask connects the pages and Python code. Functions such as `submit()`, `get_winning_letters()`, and `find_idol_match()` divide the quiz scoring and matching into manageable steps. The browser game in `static/game.js` uses keyboard or pointer input and draws the runner on an HTML canvas.
- **Data and file I/O:** Dictionaries and lists hold quiz dimensions, questions, scale choices, and idol types. `mbti.json` stores quiz and result information; `users.json` and `user_mbti.json` store account and quiz data. Python reads and writes these JSON files. The app also serves `my_photo.png` as the game character image.
- **Data analysis:** Each answer is converted to a score relative to neutral. Scores accumulate for one of the two letters in each MBTI dimension. The higher-scoring letter from each dimension forms the result type. If there is no exact idol match, the app compares the four letters and chooses the closest listed type.
- **Error handling:** The quiz rejects answers outside its displayed scale with an HTTP 400 response. Login-protected routes redirect users who are not signed in, and registration checks required fields, duplicate usernames, and matching passwords. The Pygame examples report a clear error if the player image is missing.
- **Web scraping and Pandas:** Neither is used in this project. The quiz and idol data are provided locally in JSON; the app does not fetch or scrape a website, and it does not use Pandas or DataFrames. The analysis is implemented with standard Python data structures and functions.

## Running the web app

1. Open a terminal in the `Ass4` folder.
2. Run `python web_app.py` (Flask must be installed).
3. Open `http://127.0.0.1:5000` in a browser.
4. Register or log in, take the quiz, and view the result. From the result page, choose **Play K-pop Runner**; press **Space** or tap to jump, and press **R** or the restart button after a collision.

`GM1.py`, `GM2.py`, and `GM3.py` are separate Pygame runner experiments; they are not required to run the Flask web app.

## Basic testing plan

- Register a new account, then log out and log back in.
- Submit quiz answers and confirm a four-letter type, description, and idol match appear.
- Try to submit without selecting an answer and confirm the form requires one.
- Visit a protected page while logged out and confirm the app redirects to login.
- Play the browser game, collide with an obstacle, and confirm restart works.
- Confirm saved account and quiz data appear in their JSON files.

## AI acknowledgement

AI assistance was used to inspect the existing Ass4 files and draft this README. The descriptions above reflect the code currently in the project; no web-scraping or Pandas feature is claimed.
