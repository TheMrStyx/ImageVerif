
# Image Integrity in the AI Era

## Project Overview  
This project provides a framework for **verifying the authenticity of digital images** in the age of AI and misinformation.  
It combines **image forensics, cryptography, and machine learning** into a pipeline that can detect tampering, certify authentic media, and preserve user privacy.  

# Project Goal
The goal of this project is to provide a secure pipeline that verifies the authenticity of digital images and prevents the misrepresentation of manipulated or AI-generated images as authentic.

## Features  
- **Local privacy-first tool**  
  - RSA key pair generation  
  - AES decryption of downloaded image packages  
  - PyQt6 GUI for user interaction  
- **Web platform** (Django + React + SQLite)  
  - User registration with digital signatures  
  - Image upload with duplicate prevention (hash-based)  
  - Image retrieval with watermarked + signed output  
- **Image forensic analysis**  
  - Camera profile + EXIF validation  
  - Error Level Analysis (ELA) for tamper detection  
  - Convolutional Neural Network trained on CASIA 2.0 (95.7% F1 score)  
  - Watermark embedding for tamper localization  
  - Perceptual Hashing for content sanitization  
- **Security**  
  - RSA + AES hybrid encryption  
  - Digital signatures for integrity and attribution  
  - Anonymous but provable user attribution  

---

## System Architecture  
- **Local Tool:** PyQt6 GUI, key management, AES decryption, signature verification  
- **Server:** Django REST framework (backend), SQLite database (users, images, cameras)  
- **Frontend:** React + Vite + Bootstrap UI for uploads, downloads, and verification  

---

## 📂 Repository Structure (suggested)  


├── local_tool/ # PyQt6 app for key management and decryption
│ ├── gui.py
│ ├── keygen.py
│ └── decrypt.py
│
├── server/ # Django backend
│ ├── manage.py
│ ├── api/ # REST API endpoints
│ ├── models/ # User, Image, Camera models
│ └── utils/ # Forensics + crypto functions
│
├── frontend/ # React app
│ ├── src/
│ ├── components/
│ └── pages/
│
├── cnn_model/ # ELA preprocessing + CNN training scripts
│ ├── train.py
│ ├── evaluate.py
│ └── model.py
│
├── data/ # Example datasets / camera profiles
│
└── README.md # Project documentation

