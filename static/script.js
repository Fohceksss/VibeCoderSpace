const LANG_ID = {
    'python':     71,
    'javascript': 63,
    'cpp':        54,
    'sql':        82,
    'bash':       46,
};

async function runCode() {
    const runBtn     = document.getElementById('runBtn');
    const outputDiv  = document.getElementById('output');
    const sourceCode = document.getElementById('codeContent').value;
    const langKey    = document.getElementById('codeLang').value;

    const languageId = LANG_ID[langKey];
    if (!languageId) {
        outputDiv.innerHTML = `<span class="text-yellow-400">Виконання <b>${langKey}</b> не підтримується.</span>`;
        return;
    }

    runBtn.disabled = true;
    runBtn.innerHTML = `<i data-feather="loader" class="w-4 h-4 animate-spin"></i> Виконується...`;
    feather.replace();
    outputDiv.innerHTML = `<span class="text-slate-500 animate-pulse">⏳ Відправляємо код...</span>`;

    try {
        const submitRes = await fetch('/run-code', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                source_code: sourceCode,
                language_id: languageId,
                stdin: '',
            }),
        });

        if (!submitRes.ok) {
            const err = await submitRes.text();
            outputDiv.innerHTML = `<span class="text-red-400">Помилка ${submitRes.status}: ${esc(err)}</span>`;
            resetBtn(runBtn);
            return;
        }

        const { token, error } = await submitRes.json();
        if (error) {
            outputDiv.innerHTML = `<span class="text-red-400">Помилка: ${esc(error)}</span>`;
            resetBtn(runBtn);
            return;
        }
        if (!token) {
            outputDiv.innerHTML = `<span class="text-red-400">Не вдалось отримати токен від Judge0.</span>`;
            resetBtn(runBtn);
            return;
        }

        outputDiv.innerHTML = `<span class="text-slate-500 animate-pulse">⏳ Запускаємо код...</span>`;

        let result = null;
        for (let i = 0; i < 20; i++) {
            await sleep(800);
            const pollRes = await fetch(`/run-code/${token}`);
            if (!pollRes.ok) continue;
            const data = await pollRes.json();
            if (data.status && data.status.id >= 3) {
                result = data;
                break;
            }
        }

        resetBtn(runBtn);

        if (!result) {
            outputDiv.innerHTML = `<span class="text-yellow-400">Час очікування вийшов. Спробуйте ще раз.</span>`;
            return;
        }

        let html = '';

        if (result.compile_output && result.compile_output.trim()) {
            html += `<span class="text-yellow-400">Помилка компіляції:\n${esc(result.compile_output)}</span>`;
        }
        if (result.stdout && result.stdout.trim()) {
            html += `<span class="text-green-400">${esc(result.stdout)}</span>`;
        }
        if (result.stderr && result.stderr.trim()) {
            html += `${html ? '\n' : ''}<span class="text-red-400">${esc(result.stderr)}</span>`;
        }

        if (!html) {
            const sid = result.status?.id;
            if (sid === 3) {
                html = `<span class="text-slate-500">✓ Програма завершилась без виводу (exit code 0)</span>`;
            } else if (sid === 5) {
                html = `<span class="text-yellow-400">⏱ Перевищено час виконання</span>`;
            } else if (sid === 6) {
                html = `<span class="text-red-400">💥 Помилка компіляції</span>`;
            } else {
                html = `<span class="text-yellow-400">Статус: ${esc(result.status?.description || 'Unknown')}</span>`;
            }
        }

        outputDiv.innerHTML = html;

    } catch (err) {
        outputDiv.innerHTML = `<span class="text-red-400">Мережева помилка: ${esc(err.message)}</span>`;
        resetBtn(runBtn);
    }
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

function resetBtn(btn) {
    btn.disabled = false;
    btn.innerHTML = `<i data-feather="play" class="w-4 h-4 fill-current"></i> RUN`;
    feather.replace();
}

function esc(text) {
    if (!text) return '';
    return String(text)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

function copyToClipboard() {
    const code = document.getElementById('codeContent').value;
    navigator.clipboard.writeText(code).then(() => {
        const btn = event.currentTarget;
        const orig = btn.innerHTML;
        btn.innerHTML = `<i data-feather="check" class="w-4 h-4"></i>`;
        feather.replace();
        setTimeout(() => { btn.innerHTML = orig; feather.replace(); }, 1500);
    });
}