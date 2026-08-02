#!/bin/bash

# Install FFmpeg (Render ke Linux environment mein)
apt-get update
apt-get install -y ffmpeg

# Python dependencies install karo
pip install -r requirements.txt

# Bot run karo
python bot.py