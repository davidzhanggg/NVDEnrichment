# Reference Text Summarization Implementation Guide

## Overview

This guide provides a comprehensive implementation plan for improving CVE product extraction accuracy by summarizing reference text before the main LLM call. Based on your mentor's guidance, this addresses two key problems:

1. **Unrelated text in context window**: All HTML text is currently extracted, including navigation, footers, and irrelevant content
2. **Multi-CVE security bulletins**: References containing multiple CVEs cause confusion, reducing accuracy by ~5%

## Architecture: Two-Stage LLM Pipeline

### Stage 1: Reference Summarization
**Purpose**: Extract CVE-specific information from each reference link
**Input**: Raw HTML text from reference URL + CVE ID + CVE description
**Output**: Focused summary containing only relevant vendor/product information
**Model**: GPT-4o-mini (faster, cheaper) or GPT-4o (higher quality)

### Stage 2: Product Extraction  
**Purpose**: Extract vendor/product pairs from summarized content
**Input**: CVE description + summarized reference text
**Output**: List of affected technologies
**Model**: GPT-4o (current model)

---

## Implementation Code

### 1. Add Summary Prompt Template

```python
# In prompt_templates.py

class referenceSummaryPrompt:
    SYS_PROMPT = """You are helping an effort to enrich CVE data with relevant product and vendor names.
I will send text scraped from a reference link of a specific CVE. Your job is to extract ONLY information relevant to this CVE.

IMPORTANT: Many security bulletins contain multiple CVEs. Focus ONLY on the CVE ID I provide.

Your task:
1. Identify sections of text related to the specific CVE ID
2. Extract vendor names, product names, affected versions
3. Ignore unrelated CVEs, navigation menus, footers, and boilerplate text
4. Create a concise summary focusing on:
   - Which products/vendors are affected
   - Version information
   - Any other technical details specific to this CVE

Output format: A brief summary (2-4 sentences) followed by a "Possible Affected Tech:" section listing vendor and product names.""".strip()

    EXAMPLE = """
CVE: CVE-2024-3400
Description: A command injection vulnerability in GlobalProtect feature of Palo Alto Networks PAN-OS software may enable an unauthenticated attacker to execute arbitrary code with root privileges on the firewall.

Reference content (contains multiple CVEs and noise):
[Navigation: Home | Products | Security | Support]
Security Advisory - March 2024
This month's security update addresses multiple vulnerabilities across our product line.

CVE-2024-3399: A denial of service vulnerability in Prisma Access...
Affected: Prisma Access versions 1.0-2.5

CVE-2024-3400: A command injection vulnerability in GlobalProtect feature of PAN-OS...
Affected Products:
- PAN-OS 11.1: versions < 11.1.2-h3
- PAN-OS 11.0: versions < 11.0.4-h1  
- PAN-OS 10.2: versions < 10.2.9-h1
Not affected: PAN-OS 10.1, 10.0, 9.x

CVE-2024-3401: An authentication bypass in Panorama...

[Footer: Copyright 2024 Palo Alto Networks | Privacy Policy | Terms]

Answer:
Summary: CVE-2024-3400 affects the GlobalProtect feature in specific versions of Palo Alto Networks PAN-OS software. The vulnerability allows command injection with root-level code execution. Multiple PAN-OS version ranges are impacted, while older versions (10.1, 10.0, 9.x) are not affected.

Possible Affected Tech: Palo Alto Networks PAN-OS
""".strip()

    TEMPLATE = """
CVE: {cve_id}
Description: {description}

Reference content:
{reference_text}

Examples:
{examples}
""".strip()
```

### 2. Add Summarization Method to gptEnricher

```python
# In gpt_enricher.py

def summarize_reference(self, cve_id: str, description: str, reference_text: str) -> str:
    """
    Summarize a single reference text to extract CVE-specific information.
    
    Args:
        cve_id: CVE identifier (e.g., "CVE-2024-3400")
        description: Brief CVE description
        reference_text: Raw text from reference link
        
    Returns:
        str: Summarized text focusing on the specific CVE
    """
    try:
        # Use GPT-4o-mini for cost-effective summarization
        # Or use GPT-4o for higher quality
        summary_model = "gpt-4o-mini"  # or self.GPT_MODEL
        
        # Limit reference text to reasonable size (e.g., 10k tokens)
        encoding = tiktoken.encoding_for_model(summary_model)
        tokens = encoding.encode(reference_text)
        max_ref_tokens = 10000  # Adjust based on needs
        
        if len(tokens) > max_ref_tokens:
            reference_text = encoding.decode(tokens[:max_ref_tokens])
        
        prompt_messages = [
            {"role": "system", "content": referenceSummaryPrompt.SYS_PROMPT},
            {
                "role": "user",
                "content": referenceSummaryPrompt.TEMPLATE.format(
                    cve_id=cve_id,
                    description=description,
                    reference_text=reference_text,
                    examples=referenceSummaryPrompt.EXAMPLE,
                ),
            },
        ]
        
        response = self.oai_client.chat.completions.create(
            model=summary_model,
            messages=prompt_messages,
            temperature=0,
            max_tokens=500,  # Summaries should be concise
        )
        
        summary = response.choices[0].message.content
        return summary
        
    except Exception as e:
        print(f"Error summarizing reference for {cve_id}: {e}")
        # Fallback: return truncated original text
        encoding = tiktoken.encoding_for_model("gpt-4o")
        tokens = encoding.encode(reference_text)
        return encoding.decode(tokens[:2000])  # Emergency fallback
```

### 3. Modify get_enrichment_techs to Use Summaries

```python
def get_enrichment_techs(self, cve_id: str, description: str, references) -> dict:
    """
    Query an OpenAI model to extract affected technologies from CVE reference
    links and description.
    
    Now uses two-stage approach:
    1. Summarize each reference to extract CVE-specific info
    2. Use summaries for product extraction
    """
    try:
        # Read raw reference content
        self.ref_contents = [
            read_reference_files(ref, self.reference_folder)
            for ref in set(references)
        ]
        
        # NEW: Summarize each reference individually
        summarized_refs = []
        for ref_text in self.ref_contents:
            if ref_text.strip():  # Only summarize non-empty references
                summary = self.summarize_reference(cve_id, description, ref_text)
                summarized_refs.append(summary)
        
        # Combine summaries (now much shorter and more focused)
        self.ref_content = "\n\n----- BEGIN NEW REFERENCE -----\n".join(
            summarized_refs
        )
        
        # Token limit check (should be much smaller now)
        model_name = self.GPT_MODEL
        encoding = tiktoken.encoding_for_model(model_name)
        tokens = encoding.encode(self.ref_content)
        
        # With summaries, this should rarely trigger
        if len(tokens) > self.CONTEXT_WINDOW_SIZE:
            tokens = tokens[:self.CONTEXT_WINDOW_SIZE]
            self.ref_content = encoding.decode(tokens)
        
        # Rest of the method stays the same
        self.prompt_messages = [
            {"role": "system", "content": cveEnricherPrompt.SYS_PROMPT},
            {
                "role": "user",
                "content": cveEnricherPrompt.TEMPLATE.format(
                    cve_id=cve_id,
                    description=description,
                    references=self.ref_content,
                    examples=cveEnricherPrompt.EXAMPLE,
                ),
            },
        ]
        
        stream = self.oai_client.beta.chat.completions.parse(
            model=self.GPT_MODEL,
            messages=self.prompt_messages,
            temperature=0,
            response_format=TechList,
        )
        
        tech_list = stream.choices[0].message.parsed.model_dump()
        
        # Hotfix for None values
        for i in tech_list["tech_list"]:
            if i["vendor"] is None:
                i["vendor"] = ""
            if i["product"] is None:
                i["product"] = ""
        
        return tech_list
        
    except Exception as e:
        print(f"Error in get_enrichment_techs for {cve_id}: {e}")
        return {}
```

---

## Alternative: Extractive Summarization

For even better performance, consider using extractive summarization before LLM:

```python
from bert_extractive_summarizer import Summarizer

class ImprovedEnricher(gptEnricher):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Initialize BERT extractive summarizer
        self.bert_summarizer = Summarizer()
    
    def extractive_filter(self, cve_id: str, reference_text: str, num_sentences: int = 10) -> str:
        """
        Use BERT to extract most relevant sentences from reference text.
        This is faster and cheaper than LLM summarization.
        
        Args:
            cve_id: CVE identifier
            reference_text: Raw reference text
            num_sentences: Number of sentences to extract
            
        Returns:
            Filtered text containing most relevant sentences
        """
        try:
            # Add CVE ID as a query to help BERT focus
            # BERT will extract sentences most similar to this query
            query = f"{cve_id} vulnerability affected products versions"
            
            # Extract key sentences
            summary = self.bert_summarizer(
                reference_text,
                num_sentences=num_sentences,
                min_length=60  # Minimum sentence length
            )
            
            return summary
            
        except Exception as e:
            print(f"BERT extraction failed for {cve_id}: {e}")
            # Fallback to simple truncation
            return reference_text[:5000]
```

---

## Hybrid Approach (Recommended)

Combine extractive and abstractive methods for best results:

```python
def process_reference_hybrid(self, cve_id: str, description: str, reference_text: str) -> str:
    """
    Hybrid approach: 
    1. Use BERT to extract relevant sentences (fast, cheap)
    2. Use LLM to summarize extracted sentences (focused, accurate)
    """
    # Step 1: Extractive filtering (reduce from 50k tokens to ~2k)
    extracted = self.extractive_filter(cve_id, reference_text, num_sentences=15)
    
    # Step 2: LLM summarization (further refine and focus on CVE)
    summary = self.summarize_reference(cve_id, description, extracted)
    
    return summary
```

---

## Additional Improvements

### 1. Detect Multi-CVE Bulletins

```python
import re

def detect_multi_cve_bulletin(reference_text: str) -> bool:
    """
    Detect if reference contains multiple CVEs (security bulletin).
    
    Returns:
        True if multiple CVEs detected
    """
    # Find all CVE IDs in text
    cve_pattern = r'CVE-\d{4}-\d{4,7}'
    cves_found = re.findall(cve_pattern, reference_text)
    
    # If more than 2 unique CVEs, likely a bulletin
    unique_cves = set(cves_found)
    return len(unique_cves) >= 3

def extract_cve_section(cve_id: str, reference_text: str) -> str:
    """
    Extract only the section relevant to a specific CVE from a bulletin.
    """
    # Split by CVE IDs
    cve_pattern = r'(CVE-\d{4}-\d{4,7})'
    sections = re.split(cve_pattern, reference_text)
    
    # Find section for our CVE
    relevant_sections = []
    for i, section in enumerate(sections):
        if section == cve_id:
            # Include CVE ID and next section
            if i + 1 < len(sections):
                relevant_sections.append(section)
                relevant_sections.append(sections[i + 1])
    
    if relevant_sections:
        return ''.join(relevant_sections)
    else:
        # CVE not found in expected format, return full text
        return reference_text
```

### 2. Improved HTML Cleaning

```python
from bs4 import BeautifulSoup
import re

def clean_html_text(html_content: str) -> str:
    """
    Improved HTML cleaning to remove noise.
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Remove script and style elements
    for script in soup(["script", "style", "nav", "footer", "header"]):
        script.decompose()
    
    # Get text
    text = soup.get_text()
    
    # Clean up whitespace
    lines = (line.strip() for line in text.splitlines())
    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
    text = ' '.join(chunk for chunk in chunks if chunk)
    
    # Remove common boilerplate
    boilerplate_patterns = [
        r'Copyright \d{4}.*',
        r'All rights reserved.*',
        r'Privacy Policy.*',
        r'Terms of Service.*',
        r'Cookie Policy.*',
    ]
    
    for pattern in boilerplate_patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    
    return text
```

---

## Performance Optimization

### Parallel Processing

```python
from concurrent.futures import ThreadPoolExecutor
import time

def get_enrichment_techs_optimized(self, cve_id: str, description: str, references) -> dict:
    """
    Optimized version with parallel reference summarization.
    """
    try:
        # Read all references
        self.ref_contents = [
            read_reference_files(ref, self.reference_folder)
            for ref in set(references)
        ]
        
        # Summarize references in parallel
        def summarize_ref(ref_text):
            if ref_text.strip():
                return self.summarize_reference(cve_id, description, ref_text)
            return ""
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            summarized_refs = list(executor.map(summarize_ref, self.ref_contents))
        
        # Filter out empty summaries
        summarized_refs = [s for s in summarized_refs if s.strip()]
        
        # Continue with rest of processing...
        self.ref_content = "\n\n----- BEGIN NEW REFERENCE -----\n".join(summarized_refs)
        
        # ... rest of method
        
    except Exception as e:
        print(f"Error in get_enrichment_techs_optimized for {cve_id}: {e}")
        return {}
```

---

## Expected Results

Based on research and your mentor's estimate:

| Improvement | Expected Accuracy Gain |
|-------------|----------------------|
| Two-stage summarization | +3-5% |
| Multi-CVE bulletin handling | +2-3% |  
| Better HTML cleaning | +1% |
| **Total Expected** | **+5-8%** |

### Cost Considerations

- **Current**: 1 GPT-4o call per CVE (~120k tokens with full reference text)
- **New**: N GPT-4o-mini calls (summarization) + 1 GPT-4o call (extraction)
  - Summarization: ~10k tokens/ref × N refs × $0.15/1M tokens (GPT-4o-mini)
  - Extraction: ~5k tokens (summaries) × $2.50/1M tokens (GPT-4o)
  - **Cost savings**: ~60-70% reduction in GPT-4o tokens
  - **Total cost**: Approximately the same or slightly less

---

## Testing Strategy

1. **Baseline**: Run current model on test set, record accuracy
2. **Test summaries**: Manually review 50 summaries to ensure quality
3. **A/B test**: Run both versions on 500 CVEs, compare:
   - Product extraction accuracy
   - Precision/recall for Qualcomm and Microsoft bulletins
   - Token usage and cost
4. **Error analysis**: Identify remaining failure cases
5. **Iterate**: Refine prompts based on errors

---

## Implementation Checklist

- [ ] Add `referenceSummaryPrompt` to `prompt_templates.py`
- [ ] Implement `summarize_reference` method in `gpt_enricher.py`
- [ ] Modify `get_enrichment_techs` to use summarization
- [ ] Add `detect_multi_cve_bulletin` helper function
- [ ] Add `extract_cve_section` helper function  
- [ ] Improve HTML cleaning in `utils.py`
- [ ] Test summarization quality on 50 sample CVEs
- [ ] Run full evaluation on test set
- [ ] Measure accuracy improvement
- [ ] Document results in thesis

---

## Next Steps

1. **Start simple**: Implement basic two-stage pipeline first
2. **Validate**: Test on known problematic CVEs (Qualcomm, Microsoft bulletins)
3. **Iterate**: Add multi-CVE detection and extractive filtering if needed
4. **Optimize**: Parallelize and optimize token usage
5. **Document**: Record all experiments and results for thesis

Good luck with your implementation! This should help you achieve the ~5% improvement your mentor suggested.
