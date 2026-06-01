# Fact Checker

Pipeline for checking a news claim against 15 news sources, comparing the
retrieved articles with an Ollama model, and saving the verified result to
SQLite.

## Run

Start Ollama first:

```powershell
ollama serve
ollama pull llama3.1
```

Then run:

```powershell
python main.py "Donald Trump Ukraine Russia peace talks" --model llama3.1
```

The result is saved to `facts.sqlite3`.

## Browser GUI

```powershell
python web_server.py
```

Open `http://localhost:8000`, paste a claim, and press **Check claim**.
If the port is busy, run `python web_server.py --port 8001`.

For detailed PyCharm console logs:

```powershell
python web_server.py --debug
```

CLI mode also supports debug logs:

```powershell
python main.py "Donald Trump Ukraine Russia peace talks" --debug
```

## Structure

- `fact_checker/sources/registry.py` contains 15 configured news parsers.
- `fact_checker/sources/rss.py` fetches RSS items and article text.
- `fact_checker/ollama_client.py` asks Ollama to compare the sources and return JSON.
- `fact_checker/db.py` stores checked facts and source reports in SQLite.
- `fact_checker/pipeline.py` ties collection, verification, and storage together.
- `web_server.py` exposes a small browser UI and API.
