# 🌱 AI-Based Plant Disease Detection System

## 📌 Project Overview

The **AI-Based Plant Disease Detection System** is a machine learning-powered application designed to identify plant diseases using leaf images. It helps farmers and agricultural users detect potential plant diseases early through image-based analysis.

The application uses a trained AI model to analyze uploaded plant images and provide disease detection results through a simple web interface.

## 🚀 Features

- 🌿 AI-based plant disease detection.
- 📸 Upload plant leaf images for analysis.
- 🤖 Deep learning model integration using YOLO.
- ⚡ Fast image prediction.
- 🖥️ User-friendly web interface.
- 📊 Displays plant disease detection results.

## 🛠️ Technologies Used

- **Programming Language:** Python
- **AI / Deep Learning:** YOLO
- **Backend:** Flask (if used in app.py)
- **Frontend:** HTML, CSS
- **Model:** Trained YOLO model (`best.pt`)
- **Configuration:** YAML

## 📂 Project Structure

```text
agri_shop/
│
├── app.py
├── best.pt
├── data.yaml
├── requirements.txt
├── seed_products.py
├── .env.example
├── BUG_REPORT.md
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
├── templates/
│   └── index.html
│
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Jothikumar10/agri_shop.git
```

### 2. Navigate to the Project Directory

```bash
cd agri_shop
```

### 3. Create a Virtual Environment

```bash
python3 -m venv .venv
```

### 4. Activate the Virtual Environment

**For macOS / Linux:**

```bash
source .venv/bin/activate
```

**For Windows:**

```bash
.venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## 🔍 How It Works

1. Open the AI Plant Disease Detection application.
2. Upload an image of a plant leaf.
3. The application processes the uploaded image.
4. The trained YOLO model analyzes the
