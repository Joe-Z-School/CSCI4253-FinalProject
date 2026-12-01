# This application serves as the main entry point for the Network Assessment API,
# setting up the Flask app and registering the necessary blueprints.

import os

from flask import Flask, redirect, url_for
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load_dotenv(os.path.join(BASE_DIR, '.env'))

from routes.assessment import assessment_bp
from routes.dashboard import dashboard_bp
from routes.targets import targets_bp
from routes.agents import agents_bp


app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'frontend', 'templates'),
    static_folder=os.path.join(BASE_DIR, 'frontend', 'static')
)


'''
Registering the blueprint for all the /assessment routes
Including /assessment/<ID> for accessing individual assessments by their ID and such
'''
app.register_blueprint(assessment_bp, url_prefix="/assessment")


app.register_blueprint(dashboard_bp, url_prefix="/dashboard")


app.register_blueprint(targets_bp, url_prefix="/targets")

app.register_blueprint(agents_bp, url_prefix="/agents")

'''
This specific route is to redirect a user to the dashboard main
page if they try to access http//url/
'''
@app.route("/")
def home():
    return redirect(url_for("dashboard.dashboard_index"))

if __name__ == "__main__":
    app.run(host="0.0.0.0",port=5000,debug=False)
