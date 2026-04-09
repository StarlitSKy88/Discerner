#!/usr/bin/env python3
"""
Creator-to-Agent
把任意创作者内容 → 变成你的专属AI助手
"""
from setuptools import setup, find_packages

setup(
    name="creator-to-agent",
    version="0.1.0",
    description="把任意创作者内容变成专属AI助手",
    long_description=open("README_en.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author="Your Name",
    author_email="you@example.com",
    url="https://github.com/yourusername/creator-to-agent",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "yt-dlp>=2024.1.0",
        "requests>=2.31.0",
    ],
    extras_require={
        "whisper": [
            "openai-whisper>=20231117",
            "pydub>=0.25.1",
            "soundfile>=0.12.1",
        ],
        "vector": [
            "faiss-cpu>=1.7.0",
            "sentence-transformers>=2.2.0",
            "chromadb>=0.4.0",
        ],
        "all": [
            "openai-whisper>=20231117",
            "pydub>=0.25.1",
            "soundfile>=0.12.1",
            "faiss-cpu>=1.7.0",
            "sentence-transformers>=2.2.0",
            "chromadb>=0.4.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "creator-to-agent=creator_to_agent:main",
        ],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    keywords="ai agent video bilibili youtube crawler",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/creator-to-agent/issues",
        "Source": "https://github.com/yourusername/creator-to-agent",
    },
)