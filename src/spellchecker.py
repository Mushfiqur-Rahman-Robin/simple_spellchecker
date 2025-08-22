import streamlit as st
import json
import re
import Levenshtein
from docx import Document
import PyPDF2
import streamlit.components.v1 as components
import html


@st.cache_data
def load_dictionary():
    """
    Load the dictionary of valid words from a JSON file.

    Returns:
        set: A set of words from the dictionary file.
             Returns an empty set if the file is missing or invalid.
    """
    try:
        with open("assets/words_dictionary.json", "r") as f:
            data = json.load(f)
            return set(data.keys())
    except FileNotFoundError:
        st.error("Dictionary file not found. Please ensure assets/words_dictionary.json exists.")
        return set()
    except json.JSONDecodeError:
        st.error("Invalid dictionary file format.")
        return set()
    except Exception as e:
        st.error(f"Error loading dictionary: {str(e)}")
        return set()


word_set = load_dictionary()


def is_misspelled(word, word_set):
    """
    Check if a word is misspelled.

    Args:
        word (str): The word to check.
        word_set (set): A set of valid dictionary words.

    Returns:
        bool: True if the word is misspelled, False otherwise.
    """
    try:
        # Ignore numbers, percentages, and numeric formats
        if re.match(r'^[\d,]+\.?\d*%?$', word):
            return False
        return word.lower() not in word_set
    except Exception:
        return True


def get_suggestions(word, word_set, n=3):
    """
    Generate spelling suggestions for a misspelled word.

    Args:
        word (str): The misspelled word.
        word_set (set): A set of valid dictionary words.
        n (int, optional): Number of suggestions to return. Defaults to 3.

    Returns:
        list: A list of suggested corrections.
    """
    try:
        lower_word = word.lower()
        candidates = [w for w in word_set if abs(len(w) - len(lower_word)) <= 2]
        scored = [(w, Levenshtein.distance(lower_word, w)) for w in candidates]
        scored.sort(key=lambda x: x[1])
        return [w for w, d in scored[:n]]
    except Exception:
        return []


def extract_text_from_docx(file):
    """
    Extract text from a DOCX file.

    Args:
        file (UploadedFile): A DOCX file uploaded via Streamlit.

    Returns:
        str: Extracted text from the document.
    """
    try:
        doc = Document(file)
        return "\n".join([para.text for para in doc.paragraphs])
    except Exception as e:
        st.error(f"Error reading DOCX file: {str(e)}")
        return ""


def extract_text_from_pdf(file):
    """
    Extract text from a PDF file.

    Args:
        file (UploadedFile): A PDF file uploaded via Streamlit.

    Returns:
        str: Extracted text from the PDF.
    """
    try:
        reader = PyPDF2.PdfReader(file)
        text = ""
        for page in reader.pages:
            try:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
            except Exception:
                continue
        return text
    except Exception as e:
        st.error(f"Error reading PDF file: {str(e)}")
        return ""


def clean_html_text(html_text):
    """
    Remove HTML tags and unescape HTML entities from text.

    Args:
        html_text (str): The raw HTML text.

    Returns:
        str: Cleaned plain text.
    """
    try:
        clean_text = re.sub(r'<[^>]+>', '', html_text)
        clean_text = html.unescape(clean_text)
        return clean_text
    except Exception:
        return html_text


def apply_corrections_to_text(original_text, corrections):
    """
    Apply spelling corrections to the original text.

    Args:
        original_text (str): The original uncorrected text.
        corrections (dict): A mapping of misspelled words to corrected words.

    Returns:
        str: The corrected text.
    """
    try:
        corrected_text = original_text
        for original_word, corrected_word in corrections.items():
            pattern = r'\b' + re.escape(original_word) + r'\b'
            corrected_text = re.sub(
                pattern, corrected_word, corrected_text, flags=re.IGNORECASE
            )
        return corrected_text
    except Exception:
        return original_text


st.set_page_config(page_title="Simple Spellchecker", layout="wide")

st.title("📝 Simple Spellchecker")
st.write(
    "Upload a document or paste text on the left, then check spelling. "
    "Corrections will appear on the right."
)

# Initialize session state variables
if "checked" not in st.session_state:
    st.session_state.checked = False
if "highlighted_text" not in st.session_state:
    st.session_state.highlighted_text = ""
if "misspelled_map" not in st.session_state:
    st.session_state.misspelled_map = {}
if "original_tokens" not in st.session_state:
    st.session_state.original_tokens = []
if "original_text" not in st.session_state:
    st.session_state.original_text = ""
if "corrections" not in st.session_state:
    st.session_state.corrections = {}
if "current_edited_text" not in st.session_state:
    st.session_state.current_edited_text = ""
if "capture_requested" not in st.session_state:
    st.session_state.capture_requested = False

# --- Layout with two columns ---
col1, col2 = st.columns(2)

with col1:
    st.subheader("✍️ Your Input Text")
    uploaded_file = st.file_uploader(
        "Upload a file (PDF, DOCX, or TXT)", type=["pdf", "docx", "txt"]
    )

    input_text = ""
    if uploaded_file:
        try:
            if uploaded_file.type == "application/pdf":
                input_text = extract_text_from_pdf(uploaded_file)
            elif (
                uploaded_file.type
                == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            ):
                input_text = extract_text_from_docx(uploaded_file)
            else:
                input_text = uploaded_file.read().decode("utf-8")
        except Exception as e:
            st.error(f"Error processing file: {str(e)}")
            input_text = ""

    user_text = st.text_area(
        "Enter or paste text here:", value=input_text, height=450, key="user_input"
    )

    if st.button("🔍 Check Spelling", use_container_width=True):
        if not user_text.strip():
            st.warning("Please enter or upload some text first.")
        else:
            try:
                st.session_state.checked = True
                st.session_state.original_text = user_text
                if "corrections" not in st.session_state:
                    st.session_state.corrections = {}

                tokens = re.split(r"(\b\w+\b)", user_text)
                st.session_state.original_tokens = tokens
                misspelled_map = {}

                progress_bar = st.progress(0, text="Checking words...")
                unique_words_to_check = sorted(
                    list(set(re.findall(r"\b\w+\b", user_text.lower())))
                )

                for i, word in enumerate(unique_words_to_check):
                    try:
                        if is_misspelled(word, word_set):
                            suggestions = get_suggestions(word, word_set, n=3)
                            misspelled_map[word] = suggestions
                        progress_bar.progress(
                            (i + 1) / len(unique_words_to_check), text=f"Analyzing: {word}"
                        )
                    except Exception:
                        continue
                progress_bar.empty()

                if not misspelled_map:
                    st.success("✅ No spelling mistakes found!")
                    st.session_state.checked = False
                else:
                    st.session_state.misspelled_map = misspelled_map
                    highlighted_parts = []
                    for token in tokens:
                        try:
                            if (
                                re.fullmatch(r"\b\w+\b", token)
                                and token.lower() in misspelled_map
                            ):
                                original_word = token
                                word_lower = original_word.lower()
                                
                                if word_lower in st.session_state.corrections:
                                    corrected_word = st.session_state.corrections[word_lower]
                                    highlighted_parts.append(html.escape(corrected_word))
                                else:
                                    suggestions = misspelled_map[word_lower]
                                    suggestion_str = ",".join(suggestions)
                                    escaped_original_word = html.escape(original_word)
                                    escaped_suggestion_str = html.escape(suggestion_str)
                                    replacement_html = f'<span class="misspelled" data-original="{escaped_original_word}" data-suggestions="{escaped_suggestion_str}">{escaped_original_word}</span>'
                                    highlighted_parts.append(replacement_html)
                            else:
                                highlighted_parts.append(html.escape(token))
                        except Exception:
                            highlighted_parts.append(html.escape(token))
                    st.session_state.highlighted_text = "".join(highlighted_parts)
                    st.rerun()
            except Exception as e:
                st.error(f"Error during spell checking: {str(e)}")
                st.session_state.checked = False

with col2:
    if st.session_state.checked:
        st.subheader("🛠️ Edit Your Text")
        st.write("Click red words for suggestions. You can also edit the text directly.")

        st.subheader("📝 Edit Your Text")
        st.write("Click on red-underlined words to see suggestions and make corrections inline.")
        
        try:
            components.html(
                f"""
                <style>
                    .editor-container {{
                        border: 2px solid #e0e0e0;
                        border-radius: 8px;
                        background: white;
                        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                        margin: 10px 0;
                    }}
                    .editor-box {{
                        padding: 20px;
                        min-height: 400px;
                        max-height: 500px;
                        overflow-y: auto;
                        background-color: white;
                        color: #333;
                        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                        font-size: 16px;
                        line-height: 1.6;
                        white-space: pre-wrap;
                        box-sizing: border-box;
                        border: none;
                        outline: none;
                    }}
                    .misspelled {{
                        text-decoration: underline wavy #ff4444;
                        cursor: pointer;
                        padding: 0 2px;
                        box-sizing: border-box;
                        background-color: rgba(255, 68, 68, 0.1);
                        border-radius: 2px;
                    }}
                    .misspelled:hover {{
                        background-color: rgba(255, 68, 68, 0.2);
                    }}
                    .suggestion-box {{
                        position: fixed;
                        background: white;
                        border: 1px solid #ddd;
                        border-radius: 6px;
                        padding: 8px 0;
                        display: none;
                        z-index: 9999;
                        min-width: 180px;
                        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
                        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    }}
                    .suggestion-item {{
                        padding: 8px 16px;
                        cursor: pointer;
                        border: none;
                        background: none;
                        width: 100%;
                        text-align: left;
                        font-size: 14px;
                        color: #333;
                    }}
                    .suggestion-item:hover {{
                        background-color: #f5f5f5;
                    }}
                    .suggestion-divider {{
                        height: 1px;
                        background-color: #eee;
                        margin: 4px 0;
                    }}
                    .ignore-item {{
                        padding: 8px 16px;
                        cursor: pointer;
                        border: none;
                        background: none;
                        width: 100%;
                        text-align: left;
                        font-size: 14px;
                        color: #666;
                        font-style: italic;
                    }}
                    .ignore-item:hover {{
                        background-color: #f5f5f5;
                    }}
                </style>
                <div class="editor-container">
                    <div id="editor" class="editor-box" contenteditable="true">{st.session_state.highlighted_text}</div>
                </div>
                <div id="suggestionBox" class="suggestion-box"></div>
                <script>
                    if (!window.spellcheckerEditorInitialized) {{
                        try {{
                            const editor = document.getElementById("editor");
                            const suggestionBox = document.getElementById("suggestionBox");
                            document.body.appendChild(suggestionBox);

                            document.body.addEventListener("click", function(e) {{
                                try {{
                                    if (e.target.classList.contains("misspelled")) {{
                                        e.stopPropagation();
                                        const wordEl = e.target;
                                        const suggestions = wordEl.dataset.suggestions.split(",").filter(s => s.trim() !== "");
                                        suggestionBox.innerHTML = "";

                                        suggestions.forEach(s => {{
                                            try {{
                                                const item = document.createElement("button");
                                                item.className = "suggestion-item";
                                                item.innerText = s;
                                                item.onclick = (event) => {{
                                                    try {{
                                                        event.stopPropagation();
                                                        const originalWord = wordEl.textContent;
                                                        
                                                        const allMisspelledWords = document.querySelectorAll('.misspelled');
                                                        allMisspelledWords.forEach(word => {{
                                                            if (word.textContent.toLowerCase() === originalWord.toLowerCase()) {{
                                                                word.outerHTML = s;
                                                            }}
                                                        }});
                                                        
                                                        suggestionBox.style.display = "none";
                                                        
                                                        if (!window.globalCorrections) window.globalCorrections = {{}};
                                                        window.globalCorrections[originalWord.toLowerCase()] = s;
                                                        sessionStorage.setItem('global_corrections', JSON.stringify(window.globalCorrections));
                                                    }} catch (err) {{
                                                        console.error('Error in suggestion click:', err);
                                                    }}
                                                }};
                                                suggestionBox.appendChild(item);
                                            }} catch (err) {{
                                                console.error('Error creating suggestion item:', err);
                                            }}
                                        }});

                                        if (suggestions.length > 0) {{
                                            const divider = document.createElement("div");
                                            divider.className = "suggestion-divider";
                                            suggestionBox.appendChild(divider);
                                        }}

                                        const ignoreItem = document.createElement("button");
                                        ignoreItem.className = "ignore-item";
                                        ignoreItem.innerText = "Ignore";
                                        ignoreItem.onclick = (event) => {{
                                            try {{
                                                event.stopPropagation();
                                                const originalWord = wordEl.textContent;
                                                
                                                const allMisspelledWords = document.querySelectorAll('.misspelled');
                                                allMisspelledWords.forEach(word => {{
                                                    if (word.textContent.toLowerCase() === originalWord.toLowerCase()) {{
                                                        word.classList.remove("misspelled");
                                                        word.style.textDecoration = "none";
                                                        word.style.backgroundColor = "transparent";
                                                    }}
                                                }});
                                                
                                                suggestionBox.style.display = "none";
                                                
                                                if (!window.globalCorrections) window.globalCorrections = {{}};
                                                window.globalCorrections[originalWord.toLowerCase()] = originalWord;
                                                sessionStorage.setItem('global_corrections', JSON.stringify(window.globalCorrections));
                                            }} catch (err) {{
                                                console.error('Error in ignore click:', err);
                                            }}
                                        }};
                                        suggestionBox.appendChild(ignoreItem);

                                        const rect = wordEl.getBoundingClientRect();
                                        suggestionBox.style.left = rect.left + "px";
                                        suggestionBox.style.top = (rect.bottom + 5) + "px";
                                        suggestionBox.style.display = "block";
                                    }} else if (!suggestionBox.contains(e.target)) {{
                                        suggestionBox.style.display = "none";
                                    }}
                                }} catch (err) {{
                                    console.error('Error in click handler:', err);
                                }}
                            }});

                            document.addEventListener("click", function(e) {{
                                try {{
                                    if (!suggestionBox.contains(e.target) && !e.target.classList.contains("misspelled")) {{
                                        suggestionBox.style.display = "none";
                                    }}
                                }} catch (err) {{
                                    console.error('Error in outside click handler:', err);
                                }}
                            }});

                            function loadGlobalCorrections() {{
                                try {{
                                    const storedCorrections = sessionStorage.getItem('global_corrections');
                                    if (storedCorrections) {{
                                        window.globalCorrections = JSON.parse(storedCorrections);
                                        
                                        setTimeout(() => {{
                                            try {{
                                                const allWords = document.querySelectorAll('.misspelled');
                                                allWords.forEach(el => {{
                                                    try {{
                                                        const wordText = el.textContent.toLowerCase();
                                                        if (window.globalCorrections[wordText]) {{
                                                            const correction = window.globalCorrections[wordText];
                                                            if (correction === wordText) {{
                                                                el.classList.remove("misspelled");
                                                                el.style.textDecoration = "none";
                                                                el.style.backgroundColor = "transparent";
                                                            }} else {{
                                                                el.outerHTML = correction;
                                                            }}
                                                        }}
                                                    }} catch (err) {{
                                                        console.error('Error applying correction:', err);
                                                    }}
                                                }});
                                            }} catch (err) {{
                                                console.error('Error in correction application:', err);
                                            }}
                                        }}, 100);
                                    }}
                                }} catch (err) {{
                                    console.error('Error loading global corrections:', err);
                                }}
                            }}

                            loadGlobalCorrections();
                            window.spellcheckerEditorInitialized = true;
                        }} catch (err) {{
                            console.error('Error initializing spellchecker:', err);
                        }}
                    }}
                </script>
                """,
                height=450
            )
        except Exception as e:
            st.error(f"Error rendering editor: {str(e)}")

        st.subheader("🔄 Global Corrections")
        st.write("Corrections and ignores apply across the text for this session.")

        if st.session_state.corrections:
            st.write("**Applied corrections (server-side):**")
            for original, corrected in st.session_state.corrections.items():
                st.write(f"• '{original}' → '{corrected}'")

    else:
        st.info("Results will appear here after you check your text.")