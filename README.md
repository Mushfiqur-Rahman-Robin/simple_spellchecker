# 📝 Simple Spellchecker

A modern, interactive spellchecker application built with Streamlit that provides real-time spelling corrections with global word management.

## ✨ Features

- **Interactive Spell Checking**: Click on misspelled words to see suggestions and make corrections inline
- **Global Corrections**: When you correct or ignore a word, it applies to all instances throughout the text
- **Session Persistence**: Corrections are remembered during your browser session
- **File Upload Support**: Upload PDF, DOCX, or TXT files for spell checking
- **Professional UI**: Clean, modern interface similar to Google Docs or Microsoft Word
- **Real-time Feedback**: Instant visual feedback with red underlines for misspelled words

## 🚀 Getting Started

### Prerequisites

- Python 3.8 or higher
- pip or uv package manager

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd simple_spellchecker
```

2. Install dependencies:
```bash
# Using pip
pip install -r requirements.txt

# Or using uv
uv sync
```

3. Run the application:
```bash
streamlit run spellchecker.py
```

4. Open your browser and navigate to `http://localhost:8501`

## 📖 How to Use

### Basic Workflow

1. **Input Text**: 
   - Paste text directly into the text area, or
   - Upload a file (PDF, DOCX, or TXT)

2. **Check Spelling**: Click the "Check Spelling" button to identify misspelled words

3. **Make Corrections**:
   - Click on any red-underlined word to see suggestions
   - Choose a correction from the dropdown, or click "Ignore" to keep the word as-is
   - **Global Application**: Your choice applies to ALL instances of that word in the text

4. **Session Persistence**: Your corrections are automatically saved for the current browser session

### Key Features Explained

#### Global Corrections
- When you correct "converstaional" to "conversational", ALL instances of "converstaional" in the text are automatically corrected
- When you ignore "ChatGPT", ALL instances of "ChatGPT" lose their red underlines
- No need to manually correct the same word multiple times

#### Session Storage
- Corrections persist during your browser session
- Close the browser tab to reset all corrections
- No permanent storage - each session starts fresh

#### Interactive Editor
- Professional-looking editor with clean typography
- Hover effects and visual feedback
- Dropdown suggestions with ignore option

## 🛠️ Technical Details

### Dependencies

- **Streamlit**: Web application framework
- **python-docx**: DOCX file processing
- **PyPDF2**: PDF file processing
- **python-Levenshtein**: Word similarity calculations

### Architecture

- **Frontend**: Streamlit with custom HTML/CSS/JavaScript components
- **Backend**: Python with session state management
- **Dictionary**: English word dictionary for spell checking
- **Storage**: Browser sessionStorage for temporary persistence

### File Structure

```
incorrect_word_finder/
├── spellchecker.py      # Main application
├── assets/
│   └── words_dictionary.json # English dictionary
├── requirements.txt         # Python dependencies
├── pyproject.toml          # Project configuration
└── README.md              # This file
```

## 🎯 Use Cases

- **Document Review**: Check spelling in reports, essays, or documents
- **Content Creation**: Ensure accuracy in blog posts, articles, or emails
- **Academic Writing**: Verify spelling in research papers or assignments
- **Professional Documents**: Review business documents, proposals, or presentations

---

**Happy Spell Checking!** ✨
