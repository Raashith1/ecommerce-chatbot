import os
from unittest import result

import  pandas as pd
from pathlib import Path
import chromadb
from chromadb.utils import embedding_functions
from oauthlib.oauth2.rfc6749.endpoints import metadata
from groq import Groq
from dotenv import  load_dotenv

load_dotenv()
faq_path = Path(__file__).parent/"app/resources/faq_data.csv"
chroma_client = chromadb.Client()
collection_name_faq = "faqs"
groq_client = Groq()

ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name = "sentence-transformers/all-MiniLM-L6-v2"
)
def ingest_faq(path):
    if collection_name_faq not in [ c.name for c in chroma_client.list_collections()]:
        print("Ingesting FAQ into chromadb...")
        collection = chroma_client.get_or_create_collection(
            name=collection_name_faq,
            embedding_function=ef)
        df = pd.read_csv(path)
        docs = df['question'].to_list()
        metadata = [{'answer' : ans} for ans in df['answer'].to_list()]
        ids = [f"id_{i}" for i in range(len(docs))]

        collection.add(
            documents=docs,
            metadatas=metadata,
            ids=ids
        )
        print(f"ingested data successfully for {collection_name_faq}")
    else:
        print(f"Collection {collection_name_faq} not found.")

def get_relevant_qa(query):
    collection = chroma_client.get_collection(name = collection_name_faq)
    result = collection.query(query_texts=[query],n_results=2)
    return result

def faq_chain(query):
    result = get_relevant_qa(query)

    context = ''.join([r.get('answer') for r in result['metadatas'][0]])
    answer = generate_answer(query, context)
    return answer
def generate_answer(query,context):
    prompt = f'''Given the question and context below, generate the answer based on context only.
    If you dont know the answer inside the context then say "I dont know". Do not make things up.
    
    QUESTION:{query}
    CONTEXT: {context}
    Provide a clear answer in natural language.'''
    completion = groq_client.chat.completions.create(
        model=os.environ['GROQ_MODEL'],
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
    )

    return completion.choices[0].message.content

# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    ingest_faq(faq_path)
    query = "Do you take cash as payment option?"
    # result = get_relevant_qa(query)
    answer = faq_chain(query)
    print(answer)
