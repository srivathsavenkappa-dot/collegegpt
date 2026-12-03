# CollegeGPT

RAG chatbot that answers questions from official college PDFs, with file and page citations.
Stack: Python, Streamlit, LangChain, ChromaDB, OpenAI or Gemini API.

## Setup (Windows cmd, from this folder)

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and set `LLM_PROVIDER` (`openai` or `gemini`) and the matching API key.

Put your PDFs in `data/pdfs/` (or upload them in the sidebar), then:

```
streamlit run app.py
```

Click **Rebuild index** in the sidebar the first time and whenever PDFs change.
If you switch provider, rebuild the index (each provider keeps its own index).

## How it works

1. Ingestion: pypdf extracts text per page, split into 500-character chunks (100 overlap), embedded, stored in ChromaDB.
2. Follow-ups such as "what about end-terms?" are rewritten into standalone questions using the chat history.
3. Retrieval: top 3 chunks for the question.
4. Generation: strict prompt, answer using ONLY the context, otherwise reply
   "I cannot answer this based on the provided college documents."
5. UI shows the answer plus every retrieved file and page as sources.

## Measuring real results

Edit `eval_questions.json` to match your PDFs (the sample entries are the slide examples), then:

```
python evaluate.py
```

It prints answer accuracy, citation correctness, out-of-scope refusal rate and latency,
and saves `eval_results.csv`. Use these numbers on the Results slide.

## Known limitations

- Scanned or image-only PDFs have no text layer (OCR is future work).
- Tables in PDFs may extract poorly.
- RAG reduces hallucination but does not eliminate it. Say "grounded and citation-backed", not "100% accurate".
- The refusal relies on the prompt, so test it on your own out-of-scope questions.
