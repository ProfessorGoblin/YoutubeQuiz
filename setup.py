from setuptools import setup, find_packages

setup(
    name="youtube-quiz-generator",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "email-validator>=2.2.0",
        "flask>=3.1.1",
        "flask-sqlalchemy>=3.1.1",
        "google-generativeai>=0.8.5",
        "gunicorn>=23.0.0",
        "markdown>=3.8",
        "openai>=1.88.0",
        "psycopg2-binary>=2.9.10",
        "requests>=2.32.4",
        "sqlalchemy>=2.0.41",
        "werkzeug>=3.1.3",
        "youtube-transcript-api>=1.1.0",
    ],
    python_requires=">=3.11",
)