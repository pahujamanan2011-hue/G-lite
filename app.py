from flask import Flask, render_template, request
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)

# 1. HOME & SEARCH RESULTS
@app.route('/', methods=['GET'])
def index():
    query = request.args.get('q')
    if not query:
        return render_template('index.html')
    
    # We use DuckDuckGo's HTML-only site as a fallback proxy for Google results
    search_url = f"https://html.duckduckgo.com/html/?q={query}"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    
    response = requests.get(search_url, headers=headers)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    results = []
    # Extract search links and snippets
    for links in soup.find_all('a', class_='result__url'):
        title_element = links.find_previous('a', class_='result__snippet')
        actual_link = links['href']
        
        # Skip internal duckduckgo links
        if not actual_link.startswith('//'):
            results.append({
                'title': links.text.strip(),
                'url': actual_link
            })
            
    return render_template('results.html', query=query, results=results[:10])

# 2. THE TEXT-ONLY PROXY (Stripping the "Fancy Stuff")
@app.route('/view')
def view_page():
    target_url = request.args.get('url')
    if not target_url:
        return "No URL provided", 400
        
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        response = requests.get(target_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # REMOVE THE FANCY STUFF (Scripts, CSS, Images, Videos, Iframes)
        for element in soup(["script", "style", "img", "video", "iframe", "noscript", "svg", "nav", "footer"]):
            element.decompose()
            
        # Extract only readable text blocks
        content = ""
        for heading in soup.find_all(['h1', 'h2', 'h3', 'p']):
            content += f"<{heading.name}>{heading.get_text()}</{heading.name}>"
            
        return render_template('proxy.html', url=target_url, content=content)
        
    except Exception as e:
        return f"Could not load page in ultra-light mode. Error: {str(e)}", 500

if __name__ == '__main__':
    app.run(debug=True)

