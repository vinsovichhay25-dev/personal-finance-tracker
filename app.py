from flask import Flask

app = Flask(__name__)


@app.route("/")
def home() -> str:
    return "Personal Finance Tracker is running!"


if __name__ == "__main__":
    app.run()
