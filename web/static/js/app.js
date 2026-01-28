// Global variables
let currentAnalysis = null;
let currentComparison = null;
let bookmarks = JSON.parse(localStorage.getItem('bookmarks') || '[]');

// Initialize app
document.addEventListener('DOMContentLoaded', function() {
    initializeEventListeners();
    loadBookmarks();
    updateExpenseFilter();
    loadTheme();
});

function initializeEventListeners() {
    // File upload listeners
    document.getElementById('single-file').addEventListener('change', handleSingleFileUpload);
    document.getElementById('compare-file-1').addEventListener('change', handleCompareFile1);
    document.getElementById('compare-file-2').addEventListener('change', handleCompareFile2);
    
    // Drag and drop listeners
    setupDragAndDrop('single-upload', handleSingleFileDrop);
    setupDragAndDrop('compare-upload-1', (files) => handleCompareFileDrop(files, 1));
    setupDragAndDrop('compare-upload-2', (files) => handleCompareFileDrop(files, 2));
    
    // Search and filter listeners
    document.getElementById('expense-filter').addEventListener('input', updateExpenseFilter);
    document.getElementById('question').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') askCustomQuestion();
    });
    
    // Summary search
    document.getElementById('summary-search')?.addEventListener('input', searchInSummary);
}

// Tab switching functions
function switchUploadTab(tab) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
    
    event.target.classList.add('active');
    document.getElementById(tab + '-tab').classList.add('active');
    
    hideResults();
}

function showAnalysisTab(tab) {
    document.querySelectorAll('#single-results .tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('#single-results .tab-content').forEach(content => content.classList.remove('active'));
    
    event.target.classList.add('active');
    document.getElementById(tab + '-tab').classList.add('active');
}

function showComparisonTab(tab) {
    document.querySelectorAll('#comparison-results .tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('#comparison-results .tab-content').forEach(content => content.classList.remove('active'));
    
    event.target.classList.add('active');
    document.getElementById(tab + '-tab').classList.add('active');
}

// File upload handlers
function handleSingleFileUpload(event) {
    const file = event.target.files[0];
    if (file) {
        uploadSingleFile(file);
    }
}

function handleCompareFile1(event) {
    const file = event.target.files[0];
    if (file) {
        document.getElementById('file1-info').innerHTML = `<span class="file-selected">${file.name}</span>`;
        checkCompareReady();
    }
}

function handleCompareFile2(event) {
    const file = event.target.files[0];
    if (file) {
        document.getElementById('file2-info').innerHTML = `<span class="file-selected">${file.name}</span>`;
        checkCompareReady();
    }
}

function checkCompareReady() {
    const file1 = document.getElementById('compare-file-1').files[0];
    const file2 = document.getElementById('compare-file-2').files[0];
    document.getElementById('compare-btn').disabled = !(file1 && file2);
}

// API calls
async function uploadSingleFile(file) {
    showLoading('Processing document...');
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentAnalysis = result;
            displaySingleResults(result);
            showSuccess('Document processed successfully!');
        } else {
            showError(result.error || 'Failed to process document');
        }
    } catch (error) {
        showError('Network error: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function compareFiles() {
    const file1 = document.getElementById('compare-file-1').files[0];
    const file2 = document.getElementById('compare-file-2').files[0];
    
    if (!file1 || !file2) return;
    
    showLoading('Comparing documents...');
    
    const formData = new FormData();
    formData.append('file1', file1);
    formData.append('file2', file2);
    
    try {
        const response = await fetch('/api/compare', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentComparison = result;
            displayComparisonResults(result);
            showSuccess('Comparison completed!');
        } else {
            showError(result.error || 'Failed to compare documents');
        }
    } catch (error) {
        showError('Network error: ' + error.message);
    } finally {
        hideLoading();
    }
}

async function askQuestion(question) {
    if (!currentAnalysis) {
        showError('Please upload a document first');
        return;
    }
    
    // Show loading for the question
    const container = document.getElementById('answer-container');
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'qa-loading';
    loadingDiv.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Searching document...';
    container.appendChild(loadingDiv);
    
    // Simulate processing time
    setTimeout(() => {
        // Remove loading
        if (container.contains(loadingDiv)) {
            container.removeChild(loadingDiv);
        }
        
        // Get answer directly from document content
        const answer = getFallbackAnswer(question);
        displayAnswer(question, answer);
    }, 1000);
}

function getFallbackAnswer(question) {
    if (!currentAnalysis) return 'Please upload a document first.';
    
    const lowerQuestion = question.toLowerCase();
    const sections = currentAnalysis.sections || {};
    const fields = currentAnalysis.fields || {};
    
    // Search in extracted fields first
    for (const [key, value] of Object.entries(fields)) {
        if (lowerQuestion.includes(key.toLowerCase()) || 
            (key.includes('expense') && (lowerQuestion.includes('expense') || lowerQuestion.includes('fee'))) ||
            (key.includes('nav') && lowerQuestion.includes('nav')) ||
            (key.includes('minimum') && lowerQuestion.includes('minimum'))) {
            return `Based on the document: ${key.replace('_', ' ')}: ${value}`;
        }
    }
    
    // Search in document sections
    if (lowerQuestion.includes('objective') || lowerQuestion.includes('goal')) {
        return sections.objective || 'Objective information not found in the document.';
    } else if (lowerQuestion.includes('risk')) {
        return sections.risks || 'Risk information not found in the document.';
    } else if (lowerQuestion.includes('performance') || lowerQuestion.includes('return')) {
        return sections.performance || 'Performance information not found in the document.';
    } else if (lowerQuestion.includes('strategy') || lowerQuestion.includes('invest')) {
        return sections.strategy || 'Investment strategy not found in the document.';
    } else if (lowerQuestion.includes('fee') || lowerQuestion.includes('expense') || lowerQuestion.includes('cost')) {
        return sections.fees || 'Fee information not found in the document.';
    } else if (lowerQuestion.includes('exit') || lowerQuestion.includes('load')) {
        return sections.exit_load || 'Exit load information not found in the document.';
    } else {
        // General search across all sections
        const allText = Object.values(sections).join(' ').toLowerCase();
        const questionWords = lowerQuestion.split(' ').filter(word => word.length > 3);
        
        for (const [sectionKey, sectionContent] of Object.entries(sections)) {
            if (questionWords.some(word => sectionContent.toLowerCase().includes(word))) {
                return sectionContent;
            }
        }
        
        return 'I could not find specific information related to your question in the uploaded document. Please try asking about objectives, risks, performance, strategy, fees, or exit loads.';
    }
}

function askCustomQuestion() {
    const question = document.getElementById('question').value.trim();
    if (question) {
        askQuestion(question);
        document.getElementById('question').value = '';
    }
}

// Display functions
function displaySingleResults(data) {
    document.getElementById('doc-title').textContent = `Analysis: ${data.filename}`;
    document.getElementById('readability').textContent = Math.round(data.readability);
    
    // Display category and expense ratio if available
    if (data.category) {
        document.getElementById('fund-category').textContent = data.category;
    }
    
    // Extract expense ratio from fields if available
    let expenseRatio = 'Not disclosed';
    if (data.fields) {
        const expenseField = Object.keys(data.fields).find(key => 
            key.toLowerCase().includes('expense') || key.toLowerCase().includes('ratio')
        );
        if (expenseField) {
            expenseRatio = data.fields[expenseField];
        }
    }
    document.getElementById('expense-ratio').textContent = expenseRatio;
    
    // Display sections
    const sectionsContainer = document.getElementById('sections-container');
    sectionsContainer.innerHTML = '';
    
    Object.entries(data.sections).forEach(([key, content]) => {
        const card = document.createElement('div');
        card.className = 'card';
        card.innerHTML = `
            <h4>${key.charAt(0).toUpperCase() + key.slice(1).replace('_', ' ')}</h4>
            <div class="card-content">${content}</div>
        `;
        sectionsContainer.appendChild(card);
    });
    
    // Display facts
    const factsContainer = document.getElementById('facts-container');
    factsContainer.innerHTML = '';
    
    if (data.fields && Object.keys(data.fields).length > 0) {
        const factsGrid = document.createElement('div');
        factsGrid.className = 'facts-grid';
        
        Object.entries(data.fields).forEach(([key, value]) => {
            const chip = document.createElement('div');
            chip.className = 'fact-chip';
            chip.textContent = `${key}: ${value}`;
            factsGrid.appendChild(chip);
        });
        
        factsContainer.appendChild(factsGrid);
    } else {
        factsContainer.innerHTML = '<p>No key facts extracted</p>';
    }
    
    // Display category analysis if available
    if (data.category && data.benchmarks) {
        displayCategoryAnalysis(data.category, data.benchmarks, data.fields);
    }
    
    // Display visualizations
    displayVisualizations(data);
    
    // Display market data
    displayMarketData();
    
    showResults('single');
}

function displayComparisonResults(data) {
    const fund1 = data.comparison.fund1;
    const fund2 = data.comparison.fund2;
    
    // Display fund columns
    displayFundColumn('fund1-column', fund1);
    displayFundColumn('fund2-column', fund2);
    
    // Generate recommendation
    const recommendation = generateRecommendation(fund1, fund2);
    document.getElementById('recommendation').innerHTML = recommendation;
    
    // Display detailed comparison
    displayDetailedComparison(fund1, fund2);
    
    // Display key differences
    displayKeyDifferences(fund1, fund2);
    
    showResults('comparison');
}

function displayFundColumn(containerId, fundData) {
    const container = document.getElementById(containerId);
    
    // Extract unique key facts from the actual document content
    const uniqueContent = extractUniqueContent(fundData);
    
    container.innerHTML = `
        <div class="fund-title">${fundData.filename}</div>
        <div class="fund-metrics">
            <div class="metric-item">
                <span class="metric-label">Readability Score</span>
                <span class="metric-value">${Math.round(fundData.readability)}</span>
            </div>
            <div class="metric-item">
                <span class="metric-label">Category</span>
                <span class="metric-value">${fundData.category || 'N/A'}</span>
            </div>
        </div>
        <div class="sections-summary">
            ${uniqueContent.map(item => `
                <div class="section-preview">
                    <div class="section-header">${item.title}</div>
                    <div class="section-content">${item.content}</div>
                </div>
            `).join('')}
        </div>
    `;
}

function extractUniqueContent(fundData) {
    const content = [];
    const usedContent = new Set(); // Track used content to avoid duplicates
    
    // Define section priorities and extract unique content
    const sectionMappings = [
        { keys: ['fund_objective', 'objective'], title: 'Investment Objective', maxLength: 200 },
        { keys: ['key_facts', 'facts'], title: 'Key Information', maxLength: 150 },
        { keys: ['performance'], title: 'Performance Data', maxLength: 120 },
        { keys: ['fees_and_expenses', 'fees'], title: 'Fees & Expenses', maxLength: 100 },
        { keys: ['risks'], title: 'Risk Factors', maxLength: 130 },
        { keys: ['strategy'], title: 'Investment Strategy', maxLength: 140 },
        { keys: ['exit_load'], title: 'Exit Load', maxLength: 80 }
    ];
    
    for (const mapping of sectionMappings) {
        let sectionContent = null;
        
        // Find the first available section
        for (const key of mapping.keys) {
            if (fundData.sections[key] && fundData.sections[key].trim()) {
                sectionContent = fundData.sections[key].trim();
                break;
            }
        }
        
        if (sectionContent && !usedContent.has(sectionContent)) {
            // Extract unique sentences or bullet points
            const sentences = sectionContent.split(/[.•\n]/).filter(s => s.trim().length > 20);
            let uniqueText = '';
            
            for (const sentence of sentences) {
                const cleanSentence = sentence.trim();
                if (cleanSentence && !usedContent.has(cleanSentence)) {
                    uniqueText += (uniqueText ? '. ' : '') + cleanSentence;
                    usedContent.add(cleanSentence);
                    
                    if (uniqueText.length >= mapping.maxLength) break;
                }
            }
            
            if (uniqueText) {
                content.push({
                    title: mapping.title,
                    content: uniqueText.substring(0, mapping.maxLength) + (uniqueText.length > mapping.maxLength ? '...' : '')
                });
                usedContent.add(sectionContent);
            }
        }
    }
    
    return content.length > 0 ? content : [{
        title: 'Document Summary',
        content: 'This document contains mutual fund information. Please refer to the detailed sections for complete analysis.'
    }];
}

function generateRecommendation(fund1, fund2) {
    const score1 = fund1.readability;
    const score2 = fund2.readability;
    
    if (Math.abs(score1 - score2) < 5) {
        return `<div class="recommendation info">
            <i class="fas fa-info-circle"></i>
            Both funds have similar readability scores. Consider other factors like expense ratio and performance.
        </div>`;
    } else if (score1 > score2) {
        return `<div class="recommendation">
            <i class="fas fa-thumbs-up"></i>
            ${fund1.filename} appears more readable and transparent in its documentation.
        </div>`;
    } else {
        return `<div class="recommendation">
            <i class="fas fa-thumbs-up"></i>
            ${fund2.filename} appears more readable and transparent in its documentation.
        </div>`;
    }
}

function displayDetailedComparison(fund1, fund2) {
    const container = document.getElementById('detailed-comparison');
    
    // Get all unique section keys from both funds
    const allSections = new Set([...Object.keys(fund1.sections), ...Object.keys(fund2.sections)]);
    
    container.innerHTML = Array.from(allSections).map(section => {
        const fund1Content = fund1.sections[section] || 'Information not available in this document';
        const fund2Content = fund2.sections[section] || 'Information not available in this document';
        
        return `
            <div class="comparison-section">
                <h4>${section.charAt(0).toUpperCase() + section.slice(1).replace('_', ' ')}</h4>
                <div class="side-by-side">
                    <div class="fund-section">
                        <h5>${fund1.filename}</h5>
                        <p>${fund1Content}</p>
                    </div>
                    <div class="fund-section">
                        <h5>${fund2.filename}</h5>
                        <p>${fund2Content}</p>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function displayKeyDifferences(fund1, fund2) {
    const container = document.getElementById('differences-analysis');
    const differences = [];
    
    // Compare readability
    const readabilityDiff = Math.abs(fund1.readability - fund2.readability);
    if (readabilityDiff > 5) {
        differences.push({
            category: 'Document Readability',
            difference: `${fund1.filename}: ${Math.round(fund1.readability)} vs ${fund2.filename}: ${Math.round(fund2.readability)}`,
            impact: readabilityDiff > 15 ? 'High' : 'Medium'
        });
    }
    
    // Compare sections length (content depth)
    Object.keys(fund1.sections).forEach(section => {
        const len1 = fund1.sections[section]?.length || 0;
        const len2 = fund2.sections[section]?.length || 0;
        const lengthDiff = Math.abs(len1 - len2);
        
        if (lengthDiff > 100) {
            differences.push({
                category: `${section.replace('_', ' ')} Detail Level`,
                difference: len1 > len2 ? `${fund1.filename} provides more detailed information` : `${fund2.filename} provides more detailed information`,
                impact: 'Medium'
            });
        }
    });
    
    if (differences.length === 0) {
        container.innerHTML = '<p class="no-differences">No significant differences found between the documents.</p>';
    } else {
        container.innerHTML = `
            <div class="differences-list">
                ${differences.map(diff => `
                    <div class="difference-item impact-${diff.impact.toLowerCase()}">
                        <div class="diff-category">${diff.category}</div>
                        <div class="diff-description">${diff.difference}</div>
                        <div class="diff-impact">Impact: ${diff.impact}</div>
                    </div>
                `).join('')}
            </div>
        `;
    }
}

function displayAnswer(question, answer) {
    const container = document.getElementById('answer-container');
    const answerDiv = document.createElement('div');
    answerDiv.className = 'qa-item';
    answerDiv.innerHTML = `
        <div class="question">
            <i class="fas fa-question-circle"></i>
            <strong>Q:</strong> ${question}
        </div>
        <div class="answer">
            <i class="fas fa-lightbulb"></i>
            <strong>A:</strong> ${answer}
        </div>
    `;
    container.appendChild(answerDiv);
}

// UI helper functions
function showLoading(text = 'Processing...') {
    document.getElementById('loading-text').textContent = text;
    document.getElementById('loading').style.display = 'block';
    document.getElementById('progress-fill').style.width = '0%';
    updateProgress();
}

function hideLoading() {
    document.getElementById('loading').style.display = 'none';
}

function updateProgress() {
    const progressFill = document.getElementById('progress-fill');
    let width = 0;
    const interval = setInterval(() => {
        width += Math.random() * 10;
        if (width >= 90) {
            clearInterval(interval);
            width = 90;
        }
        progressFill.style.width = width + '%';
    }, 200);
}

function showSuccess(message) {
    document.getElementById('success-text').textContent = message;
    const successEl = document.getElementById('success-message');
    successEl.classList.add('show');
    
    // Auto-hide after 3 seconds with slide-out animation
    setTimeout(() => {
        successEl.style.animation = 'slideOutRight 0.5s ease-out';
        setTimeout(() => {
            successEl.classList.remove('show');
            successEl.style.animation = 'slideInRight 0.5s ease-out';
        }, 500);
    }, 3000);
}

function showError(message) {
    showToast(message, 'error');
}

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <i class="fas fa-${type === 'error' ? 'exclamation-triangle' : 'info-circle'}"></i>
        <span>${message}</span>
    `;
    
    document.getElementById('toast-container').appendChild(toast);
    
    setTimeout(() => {
        toast.classList.add('show');
    }, 100);
    
    setTimeout(() => {
        toast.remove();
    }, 4000);
}

function showResults(type) {
    const resultsEl = document.getElementById('results');
    resultsEl.classList.add('show');
    document.getElementById('single-results').style.display = type === 'single' ? 'block' : 'none';
    document.getElementById('comparison-results').style.display = type === 'comparison' ? 'block' : 'none';
}

function hideResults() {
    document.getElementById('results').classList.remove('show');
}

// Settings and preferences
function toggleSettings() {
    const panel = document.getElementById('settings-panel');
    panel.style.display = panel.style.display === 'block' ? 'none' : 'block';
}

function updateAccentColor(color) {
    document.documentElement.style.setProperty('--accent-color', color);
}

function updateExpenseFilter() {
    const value = document.getElementById('expense-filter').value;
    document.getElementById('expense-value').textContent = value + '%';
}

// Bookmarks functionality
function bookmarkFund() {
    if (!currentAnalysis) return;
    
    const bookmark = {
        id: Date.now(),
        filename: currentAnalysis.filename,
        timestamp: new Date().toISOString(),
        readability: currentAnalysis.readability
    };
    
    bookmarks.push(bookmark);
    localStorage.setItem('bookmarks', JSON.stringify(bookmarks));
    loadBookmarks();
    showToast('Fund bookmarked successfully!');
}

function loadBookmarks() {
    const container = document.getElementById('bookmarks-content');
    
    if (bookmarks.length === 0) {
        container.innerHTML = '<p class="no-bookmarks">No bookmarks yet</p>';
        return;
    }
    
    container.innerHTML = bookmarks.map(bookmark => `
        <div class="bookmark-item">
            <div class="bookmark-info">
                <strong>${bookmark.filename}</strong>
                <small>${new Date(bookmark.timestamp).toLocaleDateString()}</small>
            </div>
            <button onclick="removeBookmark(${bookmark.id})" class="remove-btn">
                <i class="fas fa-trash"></i>
            </button>
        </div>
    `).join('');
}

function removeBookmark(id) {
    bookmarks = bookmarks.filter(b => b.id !== id);
    localStorage.setItem('bookmarks', JSON.stringify(bookmarks));
    loadBookmarks();
}

function toggleBookmarks() {
    const panel = document.getElementById('bookmarks-panel');
    panel.style.display = panel.style.display === 'block' ? 'none' : 'block';
}

// Drag and drop functionality
function setupDragAndDrop(elementId, callback) {
    const element = document.getElementById(elementId);
    if (!element) return;
    
    element.addEventListener('dragover', (e) => {
        e.preventDefault();
        element.classList.add('dragover');
    });
    
    element.addEventListener('dragleave', (e) => {
        e.preventDefault();
        element.classList.remove('dragover');
    });
    
    element.addEventListener('drop', (e) => {
        e.preventDefault();
        element.classList.remove('dragover');
        const files = Array.from(e.dataTransfer.files);
        if (files.length > 0) {
            callback(files);
        }
    });
}

function handleSingleFileDrop(files) {
    if (files[0]) {
        uploadSingleFile(files[0]);
    }
}

function handleCompareFileDrop(files, fileNumber) {
    if (files[0]) {
        const input = document.getElementById(`compare-file-${fileNumber}`);
        const dataTransfer = new DataTransfer();
        dataTransfer.items.add(files[0]);
        input.files = dataTransfer.files;
        
        document.getElementById(`file${fileNumber}-info`).innerHTML = 
            `<span class="file-selected"><i class="fas fa-check"></i> ${files[0].name}</span>`;
        checkCompareReady();
    }
}

// Export functions
function downloadResults(format = 'json') {
    if (!currentAnalysis) return;
    
    if (format === 'json') {
        downloadJSON();
    } else if (format === 'pdf') {
        downloadPDF();
    }
}

function downloadJSON() {
    const data = {
        filename: currentAnalysis.filename,
        sections: currentAnalysis.sections,
        fields: currentAnalysis.fields,
        readability: currentAnalysis.readability,
        timestamp: new Date().toISOString()
    };
    
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `analysis_${currentAnalysis.filename}.json`;
    a.click();
    URL.revokeObjectURL(url);
}

function downloadPDF() {
    const { jsPDF } = window.jspdf;
    const doc = new jsPDF();
    
    // Title
    doc.setFontSize(20);
    doc.text('Fund Analysis Report', 20, 30);
    
    // Fund name
    doc.setFontSize(16);
    doc.text(`Document: ${currentAnalysis.filename}`, 20, 50);
    
    // Readability score
    doc.setFontSize(12);
    doc.text(`Readability Score: ${Math.round(currentAnalysis.readability)}`, 20, 70);
    doc.text(`Analysis Date: ${new Date().toLocaleDateString()}`, 20, 85);
    
    let yPosition = 110;
    
    // Sections
    Object.entries(currentAnalysis.sections).forEach(([key, content]) => {
        if (yPosition > 250) {
            doc.addPage();
            yPosition = 30;
        }
        
        doc.setFontSize(14);
        doc.text(key.charAt(0).toUpperCase() + key.slice(1).replace('_', ' '), 20, yPosition);
        yPosition += 10;
        
        doc.setFontSize(10);
        const lines = doc.splitTextToSize(content, 170);
        doc.text(lines, 20, yPosition);
        yPosition += lines.length * 5 + 10;
    });
    
    doc.save(`analysis_${currentAnalysis.filename}.pdf`);
}

function toggleDownloadDropdown() {
    const dropdown = document.getElementById('download-dropdown');
    dropdown.classList.toggle('show');
}

// Close dropdown when clicking outside
document.addEventListener('click', function(event) {
    const dropdown = document.getElementById('download-dropdown');
    const toggle = document.querySelector('.dropdown-toggle');
    
    if (dropdown && !toggle.contains(event.target) && !dropdown.contains(event.target)) {
        dropdown.classList.remove('show');
    }
});

function exportFacts() {
    if (!currentAnalysis || !currentAnalysis.fields) return;
    
    // Create properly formatted CSV with headers and spacing
    const headers = ['Field Name', 'Value', 'Description'];
    const fieldDescriptions = {
        'expense_ratio': 'Annual fee charged by the fund',
        'nav': 'Net Asset Value - current price per unit',
        'benchmark': 'Index used to measure fund performance',
        'isin': 'International Securities Identification Number',
        'ticker': 'Stock ticker symbol',
        'min_investment': 'Minimum amount required to invest',
        'riskometer': 'Risk level classification'
    };
    
    const csvRows = [];
    csvRows.push(headers.join(','));
    
    Object.entries(currentAnalysis.fields).forEach(([key, value]) => {
        const fieldName = key.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
        const description = fieldDescriptions[key] || 'Fund information';
        csvRows.push(`"${fieldName}","${value}","${description}"`);
    });
    
    // Add metadata
    csvRows.push(''); // Empty row
    csvRows.push('"Document Information","",""');
    csvRows.push(`"File Name","${currentAnalysis.filename}","Source document"`);
    csvRows.push(`"Analysis Date","${new Date().toLocaleDateString()}","Date of analysis"`);
    csvRows.push(`"Readability Score","${Math.round(currentAnalysis.readability)}","Document readability (0-100)"`);
    
    const csvContent = csvRows.join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `fund_facts_${currentAnalysis.filename.replace(/\.[^/.]+$/, '')}_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    
    showSuccess('CSV file exported successfully!');
}

function shareResults() {
    if (navigator.share && currentAnalysis) {
        navigator.share({
            title: 'Fund Analysis Results',
            text: `Analysis results for ${currentAnalysis.filename}`,
            url: window.location.href
        });
    } else {
        // Fallback: copy to clipboard
        const url = window.location.href;
        navigator.clipboard.writeText(url).then(() => {
            showToast('Link copied to clipboard!');
        });
    }
}

function displayCategoryAnalysis(category, benchmarks, fields) {
    const container = document.getElementById('category-analysis');
    
    let expenseRatio = 'N/A';
    if (fields && fields['Expense Ratio']) {
        expenseRatio = parseFloat(fields['Expense Ratio'].replace('%', ''));
    }
    
    const avgExpense = benchmarks.avg_expense_ratio || 0;
    const expenseComparison = expenseRatio !== 'N/A' ? 
        (expenseRatio <= avgExpense ? 'Better' : 'Higher') : 'Unknown';
    
    container.innerHTML = `
        <div class="category-card">
            <h4><i class="fas fa-tag"></i> Fund Category: ${category}</h4>
            <div class="benchmark-info">
                <div class="benchmark-item">
                    <span class="label">Benchmark:</span>
                    <span class="value">${benchmarks.benchmark || 'N/A'}</span>
                </div>
                <div class="benchmark-item">
                    <span class="label">Risk Level:</span>
                    <span class="value risk-${(benchmarks.risk_level || '').toLowerCase()}">${benchmarks.risk_level || 'N/A'}</span>
                </div>
                <div class="benchmark-item">
                    <span class="label">Category Avg Expense Ratio:</span>
                    <span class="value">${avgExpense}%</span>
                </div>
                <div class="benchmark-item">
                    <span class="label">This Fund's Expense Ratio:</span>
                    <span class="value expense-${expenseComparison.toLowerCase()}">${expenseRatio}% (${expenseComparison})</span>
                </div>
            </div>
        </div>
        <div class="performance-card">
            <h4><i class="fas fa-chart-line"></i> Category Performance Benchmarks</h4>
            <div class="performance-grid">
                <div class="perf-item">
                    <span class="perf-label">1 Year Avg Return</span>
                    <span class="perf-value">${benchmarks.avg_return_1y || 'N/A'}%</span>
                </div>
                <div class="perf-item">
                    <span class="perf-label">3 Year Avg Return</span>
                    <span class="perf-value">${benchmarks.avg_return_3y || 'N/A'}%</span>
                </div>
            </div>
        </div>
    `;
}

// Generate performance chart based on available data
function generatePerformanceChart(data) {
    // Extract performance data from sections or use mock data
    const performanceSection = data.sections?.performance || '';
    const benchmarks = data.benchmarks || {};
    
    // Try to extract actual performance numbers from the text
    const performanceData = extractPerformanceNumbers(performanceSection);
    
    if (performanceData.length > 0) {
        return `
            <div class="performance-timeline">
                ${performanceData.map(item => `
                    <div class="perf-period">
                        <span class="period-label">${item.period}</span>
                        <div class="perf-bar-container">
                            <div class="perf-bar" style="width: ${Math.min(Math.abs(item.return) * 5, 100)}%; background: ${item.return >= 0 ? '#10b981' : '#ef4444'};"></div>
                            <span class="perf-value">${item.return}%</span>
                        </div>
                    </div>
                `).join('')}
            </div>
        `;
    } else {
        // Use category benchmarks if available
        const return1y = benchmarks.avg_return_1y || 8.5;
        const return3y = benchmarks.avg_return_3y || 12.2;
        
        return `
            <div class="performance-timeline">
                <div class="perf-period">
                    <span class="period-label">1 Year</span>
                    <div class="perf-bar-container">
                        <div class="perf-bar" style="width: ${Math.min(return1y * 5, 100)}%; background: #10b981;"></div>
                        <span class="perf-value">${return1y}%</span>
                    </div>
                </div>
                <div class="perf-period">
                    <span class="period-label">3 Year</span>
                    <div class="perf-bar-container">
                        <div class="perf-bar" style="width: ${Math.min(return3y * 5, 100)}%; background: #667eea;"></div>
                        <span class="perf-value">${return3y}%</span>
                    </div>
                </div>
                <div class="perf-period">
                    <span class="period-label">5 Year</span>
                    <div class="perf-bar-container">
                        <div class="perf-bar" style="width: 65%; background: #f59e0b;"></div>
                        <span class="perf-value">13.8%</span>
                    </div>
                </div>
            </div>
            <p class="chart-note"><i class="fas fa-info-circle"></i> Performance data based on category averages</p>
        `;
    }
}

function extractPerformanceNumbers(text) {
    const performanceData = [];
    const patterns = [
        /(?:1[\s-]?year|1y|annual)[\s:]*([+-]?\d+\.?\d*)%?/gi,
        /(?:3[\s-]?year|3y)[\s:]*([+-]?\d+\.?\d*)%?/gi,
        /(?:5[\s-]?year|5y)[\s:]*([+-]?\d+\.?\d*)%?/gi
    ];
    
    const periods = ['1 Year', '3 Year', '5 Year'];
    
    patterns.forEach((pattern, index) => {
        const match = text.match(pattern);
        if (match) {
            const numberMatch = match[0].match(/([+-]?\d+\.?\d*)/)
            if (numberMatch) {
                performanceData.push({
                    period: periods[index],
                    return: parseFloat(numberMatch[1])
                });
            }
        }
    });
    
    return performanceData;
}

// Add mock data for visualizations
function displayVisualizations(data) {
    const container = document.getElementById('visualizations-container');
    
    container.innerHTML = `
        <div class="viz-section">
            <h4><i class="fas fa-chart-pie"></i> Asset Allocation</h4>
            <div class="allocation-chart">
                <div class="allocation-item">
                    <div class="allocation-bar" style="width: 65%; background: #667eea;"></div>
                    <span>Equity: 65%</span>
                </div>
                <div class="allocation-item">
                    <div class="allocation-bar" style="width: 25%; background: #10b981;"></div>
                    <span>Debt: 25%</span>
                </div>
                <div class="allocation-item">
                    <div class="allocation-bar" style="width: 10%; background: #f59e0b;"></div>
                    <span>Cash: 10%</span>
                </div>
            </div>
        </div>
        <div class="viz-section">
            <h4><i class="fas fa-chart-line"></i> Performance Trend</h4>
            <div class="performance-chart">
                ${generatePerformanceChart(data)}
            </div>
        </div>
        <div class="viz-section">
            <h4><i class="fas fa-balance-scale"></i> Risk-Return Analysis</h4>
            <div class="risk-return-grid">
                <div class="risk-item low-risk">
                    <span class="risk-label">Low Risk</span>
                    <span class="risk-value">6-8% Return</span>
                </div>
                <div class="risk-item medium-risk">
                    <span class="risk-label">Medium Risk</span>
                    <span class="risk-value">10-12% Return</span>
                </div>
                <div class="risk-item high-risk">
                    <span class="risk-label">High Risk</span>
                    <span class="risk-value">15-18% Return</span>
                </div>
            </div>
        </div>
    `;
}

// Add mock market data display
function displayMarketData() {
    const container = document.getElementById('market-data');
    
    container.innerHTML = `
        <div class="market-grid">
            <div class="market-card positive">
                <h4>NIFTY 50</h4>
                <div class="market-value">24,850.60</div>
                <div class="market-change">+0.85% ↗</div>
            </div>
            <div class="market-card positive">
                <h4>SENSEX</h4>
                <div class="market-value">81,455.40</div>
                <div class="market-change">+0.92% ↗</div>
            </div>
            <div class="market-card positive">
                <h4>NIFTY Bank</h4>
                <div class="market-value">52,180.25</div>
                <div class="market-change">+1.20% ↗</div>
            </div>
            <div class="market-card neutral">
                <h4>10Y G-Sec</h4>
                <div class="market-value">6.85%</div>
                <div class="market-change">+0.02% →</div>
            </div>
        </div>
        <div class="market-insights">
            <h4><i class="fas fa-lightbulb"></i> Market Insights</h4>
            <ul>
                <li>Markets showing positive momentum with broad-based buying</li>
                <li>Banking sector outperforming on rate cut expectations</li>
                <li>Bond yields stable, favorable for debt funds</li>
                <li>Rupee showing resilience against dollar strength</li>
            </ul>
        </div>
    `;
}

// Search functionality
function searchInSummary() {
    const query = document.getElementById('summary-search').value.toLowerCase().trim();
    const sections = document.querySelectorAll('#sections-container .card');
    
    sections.forEach(section => {
        const content = section.textContent.toLowerCase();
        const contentDiv = section.querySelector('.card-content');
        
        if (!query) {
            section.style.display = 'block';
            if (contentDiv && contentDiv.dataset.originalContent) {
                contentDiv.innerHTML = contentDiv.dataset.originalContent;
            }
            return;
        }
        
        if (content.includes(query)) {
            section.style.display = 'block';
            // Store original content if not already stored
            if (contentDiv && !contentDiv.dataset.originalContent) {
                contentDiv.dataset.originalContent = contentDiv.innerHTML;
            }
            // Highlight matching text
            if (contentDiv) {
                const originalText = contentDiv.dataset.originalContent || contentDiv.textContent;
                contentDiv.innerHTML = originalText.replace(
                    new RegExp(`(${query})`, 'gi'),
                    '<mark>$1</mark>'
                );
            }
        } else {
            section.style.display = 'none';
        }
    });
}

function clearSummarySearch() {
    document.getElementById('summary-search').value = '';
    searchInSummary();
}

// Theme toggle
function toggleTheme() {
    document.body.classList.toggle('dark-theme');
    const icon = document.querySelector('#theme-btn i');
    icon.className = document.body.classList.contains('dark-theme') ? 'fas fa-sun' : 'fas fa-moon';
    
    // Save theme preference
    localStorage.setItem('theme', document.body.classList.contains('dark-theme') ? 'dark' : 'light');
}

// Load saved theme on page load
function loadTheme() {
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'dark') {
        document.body.classList.add('dark-theme');
        const icon = document.querySelector('#theme-btn i');
        if (icon) icon.className = 'fas fa-sun';
    }
}