"""
FastAPI application for AI03 - Fact Extraction & Evidence Harvesting
"""

from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import hashlib
from datetime import datetime
import uuid

from .extraction import DeterministicFactExtractor
from .storage import FactStorage


# API Models
class DocumentInput(BaseModel):
    content: str = Field(..., description="Raw text content to process")
    document_id: Optional[str] = Field(None, description="Optional document identifier")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Optional metadata")


class ExtractionResult(BaseModel):
    document_id: str
    content_hash: str
    facts_extracted: int
    facts: List[Dict[str, Any]]
    processing_time_ms: float


class FactResponse(BaseModel):
    claim_id: str
    claim_text: str
    claim_type: str
    subject: str
    predicate: str
    object: str
    evidence: List[Dict[str, Any]]
    extracted_at: str
    source_hash: str


# Initialize FastAPI app
app = FastAPI(
    title="AI03 - Fact Extraction & Evidence Harvesting",
    description="Deterministic fact extraction system with full provenance tracking",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
extractor = DeterministicFactExtractor()
storage = FactStorage()


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "system": "AI03 - Fact Extraction & Evidence Harvesting",
        "status": "operational",
        "version": "1.0.0",
        "endpoints": {
            "extract": "/api/extract",
            "facts": "/api/facts",
            "documents": "/api/documents",
            "statistics": "/api/statistics"
        }
    }


@app.post("/api/extract", response_model=ExtractionResult)
async def extract_facts(document: DocumentInput):
    """
    Extract facts from raw content with full provenance tracking.
    
    This endpoint demonstrates the core AI03 capability:
    - Deterministic extraction (same input = same output)
    - Full evidence preservation
    - Traceable source references
    """
    import time
    start_time = time.time()
    
    # Generate document ID if not provided
    doc_id = document.document_id or str(uuid.uuid4())
    
    # Compute content hash for determinism verification
    content_hash = hashlib.sha256(document.content.encode('utf-8')).hexdigest()
    
    # Store original document
    storage.store_document(
        document_id=doc_id,
        content=document.content,
        content_hash=content_hash,
        created_at=datetime.utcnow().isoformat(),
        metadata=document.metadata
    )
    
    # Extract facts
    facts = extractor.extract_facts(document.content, doc_id)
    facts_dict = [fact.to_dict() for fact in facts]
    
    # Store extracted facts
    storage.store_facts(facts_dict)
    
    processing_time = (time.time() - start_time) * 1000
    
    return ExtractionResult(
        document_id=doc_id,
        content_hash=content_hash,
        facts_extracted=len(facts),
        facts=facts_dict,
        processing_time_ms=round(processing_time, 2)
    )


@app.get("/api/facts", response_model=List[FactResponse])
async def get_facts(
    limit: int = 100,
    document_id: Optional[str] = None,
    search: Optional[str] = None
):
    """
    Retrieve extracted facts with optional filtering.
    
    Query parameters:
    - limit: Maximum number of facts to return
    - document_id: Filter by specific document
    - search: Text search across facts
    """
    if document_id:
        facts = storage.get_facts_by_document(document_id)
    elif search:
        facts = storage.search_facts(search, limit)
    else:
        facts = storage.get_all_facts(limit)
    
    return facts


@app.get("/api/documents/{document_id}")
async def get_document(document_id: str):
    """Retrieve a specific document by ID"""
    document = storage.get_document(document_id)
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return document


@app.get("/api/statistics")
async def get_statistics():
    """Get system statistics and metrics"""
    stats = storage.get_statistics()
    
    return {
        "system": "AI03",
        "statistics": stats,
        "guarantees": {
            "deterministic": True,
            "provenance_preserved": True,
            "external_dependencies": False
        }
    }


@app.post("/api/verify-determinism")
async def verify_determinism(document: DocumentInput):
    """
    Verification endpoint to prove deterministic behavior.
    
    Extracts facts twice and compares results to demonstrate
    that identical inputs produce identical outputs.
    """
    # Use fixed timestamp for determinism verification
    fixed_timestamp = "2024-01-01T00:00:00.000000"
    
    # First extraction
    facts_1 = extractor.extract_facts(document.content, "test-doc-1", extracted_at=fixed_timestamp)
    facts_dict_1 = [fact.to_dict() for fact in facts_1]
    
    # Second extraction (identical input)
    facts_2 = extractor.extract_facts(document.content, "test-doc-1", extracted_at=fixed_timestamp)
    facts_dict_2 = [fact.to_dict() for fact in facts_2]
    
    # Compare
    are_identical = facts_dict_1 == facts_dict_2
    
    return {
        "deterministic": are_identical,
        "first_extraction": {
            "fact_count": len(facts_dict_1),
            "claim_ids": [f['claim_id'] for f in facts_dict_1]
        },
        "second_extraction": {
            "fact_count": len(facts_dict_2),
            "claim_ids": [f['claim_id'] for f in facts_dict_2]
        },
        "verification": "PASS" if are_identical else "FAIL"
    }


@app.get("/demo", response_class=HTMLResponse)
async def demo_page():
    """Serve demo web interface"""
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI03 - Fact Extraction Demo</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: #0a0a0a;
            color: #e0e0e0;
            line-height: 1.6;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 40px 20px;
        }
        header {
            border-bottom: 2px solid #00ff88;
            padding-bottom: 20px;
            margin-bottom: 40px;
        }
        h1 {
            color: #00ff88;
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        .subtitle {
            color: #888;
            font-size: 1.1em;
        }
        .grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
            margin-bottom: 30px;
        }
        .panel {
            background: #1a1a1a;
            border: 1px solid #333;
            border-radius: 8px;
            padding: 25px;
        }
        h2 {
            color: #00ff88;
            margin-bottom: 15px;
            font-size: 1.3em;
        }
        textarea {
            width: 100%;
            min-height: 200px;
            background: #0a0a0a;
            border: 1px solid #333;
            border-radius: 4px;
            color: #e0e0e0;
            padding: 15px;
            font-family: 'Courier New', monospace;
            font-size: 14px;
            resize: vertical;
        }
        button {
            background: #00ff88;
            color: #0a0a0a;
            border: none;
            padding: 12px 30px;
            border-radius: 4px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            margin-top: 15px;
            transition: all 0.3s;
        }
        button:hover {
            background: #00cc6a;
            transform: translateY(-2px);
        }
        button:disabled {
            background: #333;
            color: #666;
            cursor: not-allowed;
            transform: none;
        }
        .results {
            grid-column: 1 / -1;
        }
        .fact-card {
            background: #0a0a0a;
            border-left: 3px solid #00ff88;
            padding: 15px;
            margin-bottom: 15px;
            border-radius: 4px;
        }
        .fact-header {
            display: flex;
            justify-content: space-between;
            margin-bottom: 10px;
        }
        .fact-type {
            background: #00ff88;
            color: #0a0a0a;
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: bold;
        }
        .fact-claim {
            font-size: 1.1em;
            margin-bottom: 10px;
            color: #fff;
        }
        .fact-triple {
            font-family: 'Courier New', monospace;
            font-size: 13px;
            color: #888;
            margin-bottom: 8px;
        }
        .evidence {
            background: #1a1a1a;
            border: 1px solid #333;
            padding: 10px;
            border-radius: 4px;
            font-size: 13px;
            font-style: italic;
            color: #aaa;
        }
        .provenance {
            font-size: 11px;
            color: #666;
            margin-top: 8px;
        }
        .stats {
            display: flex;
            gap: 20px;
            margin-bottom: 20px;
        }
        .stat {
            background: #1a1a1a;
            padding: 15px 25px;
            border-radius: 4px;
            border: 1px solid #333;
        }
        .stat-value {
            font-size: 2em;
            color: #00ff88;
            font-weight: bold;
        }
        .stat-label {
            color: #888;
            font-size: 0.9em;
        }
        .example-btn {
            background: #333;
            color: #00ff88;
            padding: 8px 16px;
            font-size: 14px;
            margin-right: 10px;
            margin-top: 10px;
        }
        .example-btn:hover {
            background: #444;
        }
        .loading {
            display: none;
            color: #00ff88;
            margin-top: 15px;
        }
        .loading.active {
            display: block;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>AI03 - Fact Extraction & Evidence Harvesting</h1>
            <p class="subtitle">Deterministic fact extraction with full provenance tracking</p>
        </header>

        <div class="grid">
            <div class="panel">
                <h2>Input Content</h2>
                <textarea id="contentInput" placeholder="Paste your text content here...

Example:
Apple Inc. was founded in 1976 by Steve Jobs in Cupertino. The company released iPhone in 2007. Microsoft acquired LinkedIn for $26.2 billion in 2016."></textarea>
                
                <div>
                    <button class="example-btn" onclick="loadExample(1)">Example 1</button>
                    <button class="example-btn" onclick="loadExample(2)">Example 2</button>
                    <button class="example-btn" onclick="loadExample(3)">Example 3</button>
                </div>
                
                <button onclick="extractFacts()" id="extractBtn">Extract Facts</button>
                <button onclick="verifyDeterminism()" id="verifyBtn">Verify Determinism</button>
                <div class="loading" id="loading">Processing...</div>
            </div>

            <div class="panel">
                <h2>System Guarantees</h2>
                <ul style="list-style-position: inside; color: #888;">
                    <li>✓ Deterministic extraction</li>
                    <li>✓ Full provenance preservation</li>
                    <li>✓ Evidence-backed claims</li>
                    <li>✓ Source traceability</li>
                    <li>✓ No external dependencies</li>
                    <li>✓ Reproducible outputs</li>
                </ul>
                
                <div id="stats" style="margin-top: 30px;"></div>
            </div>

            <div class="panel results">
                <h2>Extracted Facts</h2>
                <div id="results"></div>
            </div>
        </div>
    </div>

    <script>
        const examples = {
            1: "Apple Inc. was founded in 1976 by Steve Jobs in Cupertino, California. The company released iPhone in 2007. Tim Cook is CEO of Apple Inc. Microsoft acquired LinkedIn for $26.2 billion in 2016.",
            2: "Albert Einstein was born in 1879. He was a scientist who developed the theory of relativity. Google was founded in 1998 by Larry Page and Sergey Brin. The company is located in Mountain View.",
            3: "Tesla Inc. was founded in 2003. Elon Musk is CEO of Tesla Inc. The company released Model S in 2012. Amazon acquired Whole Foods for $13.7 billion in 2017. Jeff Bezos was founder of Amazon."
        };

        function loadExample(num) {
            document.getElementById('contentInput').value = examples[num];
        }

        async function extractFacts() {
            const content = document.getElementById('contentInput').value.trim();
            if (!content) {
                alert('Please enter some content to process');
                return;
            }

            const extractBtn = document.getElementById('extractBtn');
            const loading = document.getElementById('loading');
            const resultsDiv = document.getElementById('results');

            extractBtn.disabled = true;
            loading.classList.add('active');
            resultsDiv.innerHTML = '<p style="color: #888;">Processing...</p>';

            try {
                const response = await fetch('/api/extract', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ content })
                });

                const data = await response.json();
                displayResults(data);
                loadStats();
            } catch (error) {
                resultsDiv.innerHTML = `<p style="color: #ff4444;">Error: ${error.message}</p>`;
            } finally {
                extractBtn.disabled = false;
                loading.classList.remove('active');
            }
        }

        async function verifyDeterminism() {
            const content = document.getElementById('contentInput').value.trim();
            if (!content) {
                alert('Please enter some content to process');
                return;
            }

            const verifyBtn = document.getElementById('verifyBtn');
            const loading = document.getElementById('loading');
            const resultsDiv = document.getElementById('results');

            verifyBtn.disabled = true;
            loading.classList.add('active');

            try {
                const response = await fetch('/api/verify-determinism', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ content })
                });

                const data = await response.json();
                
                resultsDiv.innerHTML = `
                    <div class="fact-card">
                        <h3 style="color: ${data.deterministic ? '#00ff88' : '#ff4444'};">
                            Determinism Verification: ${data.verification}
                        </h3>
                        <p style="margin-top: 15px; color: #888;">
                            First extraction: ${data.first_extraction.fact_count} facts<br>
                            Second extraction: ${data.second_extraction.fact_count} facts<br>
                            Results identical: ${data.deterministic ? 'YES ✓' : 'NO ✗'}
                        </p>
                        <p style="margin-top: 15px; color: #aaa; font-size: 14px;">
                            This proves that identical inputs produce identical outputs, 
                            demonstrating the system's deterministic behavior.
                        </p>
                    </div>
                `;
            } catch (error) {
                resultsDiv.innerHTML = `<p style="color: #ff4444;">Error: ${error.message}</p>`;
            } finally {
                verifyBtn.disabled = false;
                loading.classList.remove('active');
            }
        }

        function displayResults(data) {
            const resultsDiv = document.getElementById('results');
            
            if (data.facts.length === 0) {
                resultsDiv.innerHTML = '<p style="color: #888;">No facts extracted from this content.</p>';
                return;
            }

            const statsHtml = `
                <div class="stats">
                    <div class="stat">
                        <div class="stat-value">${data.facts_extracted}</div>
                        <div class="stat-label">Facts Extracted</div>
                    </div>
                    <div class="stat">
                        <div class="stat-value">${data.processing_time_ms}ms</div>
                        <div class="stat-label">Processing Time</div>
                    </div>
                </div>
            `;

            const factsHtml = data.facts.map(fact => `
                <div class="fact-card">
                    <div class="fact-header">
                        <span class="fact-type">${fact.claim_type}</span>
                        <span style="color: #666; font-size: 12px;">ID: ${fact.claim_id.substring(0, 8)}...</span>
                    </div>
                    <div class="fact-claim">${fact.claim_text}</div>
                    <div class="fact-triple">
                        (${fact.subject}, ${fact.predicate}, ${fact.object})
                    </div>
                    <div class="evidence">
                        "${fact.evidence[0].snippet}"
                        <div class="provenance">
                            Source: chars ${fact.evidence[0].source_start}-${fact.evidence[0].source_end} 
                            | Document: ${fact.evidence[0].source_document_id.substring(0, 8)}...
                        </div>
                    </div>
                </div>
            `).join('');

            resultsDiv.innerHTML = statsHtml + factsHtml;
        }

        async function loadStats() {
            try {
                const response = await fetch('/api/statistics');
                const data = await response.json();
                
                const statsDiv = document.getElementById('stats');
                statsDiv.innerHTML = `
                    <h3 style="color: #00ff88; margin-bottom: 10px;">Database Statistics</h3>
                    <div style="color: #888;">
                        Documents: ${data.statistics.total_documents}<br>
                        Total Facts: ${data.statistics.total_facts}
                    </div>
                `;
            } catch (error) {
                console.error('Failed to load stats:', error);
            }
        }

        // Load stats on page load
        loadStats();
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
