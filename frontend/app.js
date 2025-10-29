document.addEventListener('DOMContentLoaded', () => {
    // Initialize Mermaid.js
    mermaid.initialize({ 
        startOnLoad: false,
        theme: 'dark', // Use 'dark' theme to match our UI
        securityLevel: 'loose'
    });

    const uploadForm = document.getElementById('upload-form');
    const zipFileInput = document.getElementById('zip-file');
    const fileName = document.getElementById('file-name');
    const searchForm = document.getElementById('search-form');
    const searchQuery = document.getElementById('search-query');
    const loadingOverlay = document.getElementById('loading-overlay');
    
    const tabs = document.querySelectorAll('.tab-button');
    const tabContents = document.querySelectorAll('.tab-content');

    // --- Tab Switching Logic ---
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            // Deactivate all
            tabs.forEach(t => t.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active-content'));
            
            // Activate clicked
            tab.classList.add('active'); // <-- FIXED: Removed extra dot from classList..add
            const tabName = tab.getAttribute('data-tab');
            document.getElementById(`${tabName}-content`).classList.add('active-content');
        });
    });

    // --- File Upload Logic ---
    zipFileInput.addEventListener('change', () => {
        fileName.textContent = zipFileInput.files.length > 0 ? zipFileInput.files[0].name : 'No file selected';
    });

    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        if (zipFileInput.files.length === 0) {
            alert('Please select a .zip file to analyze.'); // <-- FIXED: Now uses alert
            return;
        }

        const file = zipFileInput.files[0];
        const formData = new FormData();
        formData.append('zip_file', file);

        showLoading('Analyzing codebase... this may take several minutes.');

        try {
            const response = await fetch('http://localhost:8000/analyze', {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || 'Analysis failed');
            }

            const results = await response.json();
            
            // Render DFD
            renderMermaid('dfd-content', results.dfd_mermaid);
            
            // Render UID
            renderMermaid('uid-content', results.uid_mermaid);

            // Render Metadata
            const metadataContent = document.getElementById('metadata-content');
            metadataContent.innerHTML = `<pre class="bg-gray-900 p-4 rounded-lg overflow-auto">${JSON.stringify(results.metadata, null, 2)}</pre>`;

            // Switch to the DFD tab
            document.querySelector('.tab-button[data-tab="dfd"]').click();

        } catch (error) {
            console.error('Analysis error:', error);
            alert(`Error: ${error.message}`); // <-- FIXED: Now uses alert
        } finally {
            hideLoading();
        }
    });

    // --- Search Logic ---
    searchForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const query = searchQuery.value;
        if (!query) {
            alert('Please enter a search query.'); // <-- FIXED: Now uses alert
            return;
        }

        showLoading('Searching codebase...');

        try {
            const response = await fetch('http://localhost:8000/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query: query }),
            });

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || 'Search failed');
            }

            const result = await response.json();
            
            // Render search results
            const searchContent = document.getElementById('search-content');
            searchContent.innerHTML = `<pre class="bg-gray-900 p-4 rounded-lg overflow-auto">${JSON.stringify(result, null, 2)}</pre>`;
            
            // Switch to search tab
            document.querySelector('.tab-button[data-tab="search"]').click();

        } catch (error) {
            console.error('Search error:', error);
            alert(`Error: ${error.message}`); // <-- FIXED: Now uses alert
        } finally {
            hideLoading();
        }
    });

    // --- Helper Functions ---
    function showLoading(message) {
        loadingOverlay.querySelector('p').textContent = message;
        loadingOverlay.classList.remove('hidden');
    }

    function hideLoading() {
        loadingOverlay.classList.add('hidden');
    }

    async function renderMermaid(elementId, mermaidCode) {
        const contentEl = document.getElementById(elementId);
        if (!mermaidCode) {
            contentEl.innerHTML = `<p class="text-gray-400">No diagram generated.</p>`;
            return;
        }
        try {
            // Mermaid API needs a unique ID for rendering
            const uniqueId = `mermaid-${elementId}-${Date.now()}`;
            const { svg } = await mermaid.render(uniqueId, mermaidCode);
            contentEl.innerHTML = svg;
        } catch (error) {
            console.error('Mermaid render error:', error);
            contentEl.innerHTML = `<p class="text-red-400">Error rendering diagram.</p><pre>${mermaidCode}</pre>`;
        }
    }
});


