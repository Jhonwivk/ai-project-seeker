# GitHub AI Trending Analyzer

Automated scraping, classification, analysis, and visualization of AI-related projects on GitHub Trending.

## Features

- **Automated Scraping** - Collects projects from GitHub Trending (daily/weekly/monthly) across multiple programming languages
- **AI Project Detection** - Keyword-based classifier with confidence scoring to identify AI-related projects
- **Multi-dimensional Classification** - Categorizes projects by:
  - Project Type (Framework, Model, Application, Dataset, Tutorial, Infrastructure)
  - Technology Direction (LLM, CV, NLP, Generative AI, Agent, RAG, Speech, Multimodal, ML Infra)
  - Application Scenario (Chatbot, Code Assistant, Content Creation, Image/Video, Data Analysis, etc.)
- **Statistical Analysis** - Distribution analysis, rankings, cross-dimensional analysis, growth metrics
- **Visualization** - 11 types of charts including bar charts, pie charts, scatter plots, heatmaps, and word clouds
- **Report Generation** - Comprehensive Markdown reports with tables, rankings, and embedded charts
- **Scheduled Execution** - Built-in scheduler for periodic automated data collection

## Project Structure

```
github-ai-trending-analyzer/
├── main.py                 # Main entry point
├── config.yaml             # Configuration file
├── requirements.txt        # Python dependencies
├── src/
│   ├── __init__.py
│   ├── scraper.py          # GitHub trending page scraper
│   ├── classifier.py       # AI project classifier
│   ├── analyzer.py         # Data analysis & statistics
│   ├── visualizer.py       # Chart generation
│   ├── reporter.py         # Report generation
│   └── utils.py            # Utility functions
├── data/                   # Scraped data storage
├── output/                 # Reports & charts output
└── tests/
```

## Quick Start

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/Jhonwivk/github-ai-trending-analyzer.git
cd github-ai-trending-analyzer

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Usage

```bash
# Full pipeline: scrape + classify + analyze + visualize + report
python main.py

# Scrape only (save data for later analysis)
python main.py --scrape-only

# Analyze existing data
python main.py --analyze-only
python main.py --analyze-only --data-file data/trending_20240101_120000.json

# Specific periods
python main.py --periods daily weekly

# Specific languages
python main.py --languages python javascript

# Fetch repository topics for better classification (slower)
python main.py --fetch-topics

# Skip charts or reports
python main.py --no-charts
python main.py --no-report

# Custom output directory
python main.py --output-dir my_output

# Run on daily schedule
python main.py --schedule

# Debug logging
python main.py --log-level DEBUG
```

## Configuration

Edit `config.yaml` to customize:

- **Scraping**: Request delays, retries, timeout, language filters
- **Classification**: AI keywords, project types, tech directions, application scenarios
- **Analysis**: Minimum stars threshold, trend window
- **Output**: File formats, chart DPI, styles
- **Schedule**: Enable/disable, daily run time

## Output

### Generated Files

| File | Description |
|------|-------------|
| `data/trending_YYYYMMDD_HHMMSS.json` | Raw scraped data |
| `output/ai_projects_YYYYMMDD_HHMMSS.csv` | Classified AI projects (CSV) |
| `output/ai_projects_YYYYMMDD_HHMMSS.json` | Classified AI projects (JSON) |
| `output/ai_trending_report_YYYYMMDD.md` | Analysis report (Markdown) |
| `output/*.png` | Visualization charts |

### Charts Generated

1. **AI Ratio Pie** - AI vs non-AI project ratio
2. **Language Distribution** - Programming language breakdown
3. **Tech Direction** - Technology direction distribution
4. **Project Type** - Project type distribution
5. **App Scenario** - Application scenario distribution
6. **Stars Scatter** - Stars vs growth scatter plot
7. **Keyword Cloud** - AI keyword word cloud
8. **Top Projects** - Top 15 AI projects by stars
9. **Period Comparison** - Daily/weekly/monthly comparison
10. **Heatmap** - Tech direction vs language heatmap
11. **Owner Distribution** - Top organizations/users

## Analysis Dimensions

### Technology Directions

| Direction | Description |
|-----------|-------------|
| LLM | Large Language Models (GPT, LLaMA, Mistral, etc.) |
| CV | Computer Vision (object detection, segmentation, OCR) |
| NLP | Natural Language Processing (text analysis, translation) |
| Generative | Generative AI (Stable Diffusion, image generation) |
| Agent | AI Agents (autonomous agents, multi-agent systems) |
| RAG | Retrieval-Augmented Generation (vector DB, embeddings) |
| Speech | Speech & Audio (TTS, ASR, Whisper) |
| Multimodal | Multimodal AI (vision-language models) |
| ML Infra | ML Infrastructure (MLOps, serving, training) |

### Project Types

| Type | Description |
|------|-------------|
| Framework | Libraries, SDKs, toolkits |
| Model | Pretrained models, checkpoints |
| Application | Apps, tools, platforms, chatbots |
| Dataset | Datasets, benchmarks |
| Tutorial | Tutorials, courses, awesome lists |
| Infrastructure | Deployment, serving, training pipelines |

## Tech Stack

- **Python 3.10+** - Core language
- **requests + BeautifulSoup4** - Web scraping
- **pandas** - Data manipulation
- **matplotlib + seaborn** - Data visualization
- **wordcloud** - Word cloud generation
- **Rich** - Terminal output formatting
- **PyYAML** - Configuration management
- **schedule** - Task scheduling
- **Jinja2** - Template rendering

## License

MIT License
