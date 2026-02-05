async function runCode() {
        const runBtn = document.getElementById('runBtn');
        const outputDiv = document.getElementById('output');

        // 1. Отримуємо дані з прихованих полів
        const sourceCode = document.getElementById('codeContent').value;
        let language = document.getElementById('codeLang').value;

        // 2. Адаптація назв мов для API (Piston)
        // Piston розуміє 'python', 'cpp' (як c++), 'javascript' (як node)
        const langMap = {
            'python': { language: 'python', version: '3.10.0' },
            'javascript': { language: 'javascript', version: '18.15.0' },
            'cpp': { language: 'c++', version: '10.2.0' },
            'sql': { language: 'sqlite3', version: '3.36.0' },
            'bash': { language: 'bash', version: '5.2.0' }
        };

        const config = langMap[language];

        if (!config) {
            outputDiv.innerHTML = `<span class="text-yellow-500">Sorry, running ${language} is not supported in this browser environment yet.</span>`;
            return;
        }

        // 3. Візуальний ефект "Завантаження"
        runBtn.disabled = true;
        runBtn.innerHTML = `<i data-feather="loader" class="w-4 h-4 animate-spin"></i> RUNNING...`;
        feather.replace(); // Оновити іконки
        outputDiv.innerHTML = `<span class="text-slate-500 animate-pulse">Compiling and executing remote container...</span>`;

        try {
            // 4. Запит до Piston API
            const response = await fetch('https://emkc.org/api/v2/piston/execute', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    language: config.language,
                    version: config.version,
                    files: [
                        { content: sourceCode }
                    ]
                })
            });

            const data = await response.json();

            // 5. Обробка результату
            runBtn.disabled = false;
            runBtn.innerHTML = `<i data-feather="play" class="w-4 h-4 fill-current"></i> RUN CODE`;
            feather.replace();

            if (data.run) {
                // Якщо є вивід (stdout)
                if (data.run.stdout) {
                    outputDiv.innerHTML = `<span class="text-green-400">${escapeHtml(data.run.stdout)}</span>`;
                }
                // Якщо є помилки (stderr)
                else if (data.run.stderr) {
                    outputDiv.innerHTML = `<span class="text-red-400">${escapeHtml(data.run.stderr)}</span>`;
                }
                // Якщо нічого не вивело
                else {
                    outputDiv.innerHTML = `<span class="text-gray-500">Program finished with exit code ${data.run.code} (No output)</span>`;
                }
            } else {
                outputDiv.innerHTML = `<span class="text-red-500">API Error: ${data.message || 'Unknown error'}</span>`;
            }

        } catch (error) {
            runBtn.disabled = false;
            runBtn.innerText = "RUN CODE";
            outputDiv.innerHTML = `<span class="text-red-500">Network Error: ${error.message}</span>`;
        }
    }

    function escapeHtml(text) {
        return text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    // Функція копіювання
    function copyToClipboard() {
        const code = document.getElementById('codeContent').value;
        navigator.clipboard.writeText(code);
        alert('Code copied to clipboard!');
    }