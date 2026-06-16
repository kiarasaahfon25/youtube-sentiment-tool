import os
import numpy as np
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")


def getEmbedding(text): 
    embedding= model.encode(text)
    return embedding