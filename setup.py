#!/usr/bin/env python3
"""
Setup.py for backward compatibility with deployment systems
that don't support modern pyproject.toml with uv
"""

from setuptools import setup, find_packages

# Read dependencies from pyproject.toml equivalent
dependencies = [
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
    "youtube-transcript-api>=1.1.0"
]

setup(
    name="youtube-quiz-generator",
    version="1.0.0",
    description="AI-powered educational platform that transforms YouTube videos into interactive learning quizzes",
    author="YouTube Quiz Generator",
    python_requires=">=3.11",
    install_requires=dependencies,
    packages=find_packages(),
    entry_points={
        'console_scripts': [
            'youtube-quiz=main:app',
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Education",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)