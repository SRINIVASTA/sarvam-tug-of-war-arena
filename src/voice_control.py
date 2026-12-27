import streamlit as st
import streamlit.components.v1 as components

DEFAULT_STREAMS = (
    "Brain Training - Logical Reasoning & IQ Puzzles",
    "Class 1 (Add & Subtract ≤ 10)",
    "Class 2-5 (Operations & Mult/Div)",
    "Class 6-8 (Percentages & Algebra)",
    "Class 9-10 (Quadratics, Coord Geometry & Trig)",
    "Inter - MPC (Calculus, Matrices & Trig)",
    "Inter - BiPC (Genetics, pH & Bio-Calculations)",
    "Inter - MEC / CEC (Commerce, Economics & Stats)",
    "Entrance - EAPCET / JEE (Vectors, Limits & Complex)",
    "Competitive - GATE (Engg Math & Aptitude)",
    "B.Tech - CSE / IT (Discrete Math, Binary & Big-O)",
    "B.Tech - ECE / EEE (Circuits, Signals & Laplace)",
    "B.Tech - Mechanical (Thermo, Fluids & Mechanics)",
    "B.Tech - Civil (Structures, Concrete & Geotech)",
    "Competitive - RRB / SSC / Banking Aptitude",
    "Bilingual Word Problems (Real-Life Bharat Math)",
    "B.Tech - AI & Data Science (ML Math & Neural Nets)",
    "Vedic Maths & Speed Calculation Tricks",
)

DEFAULT_WIN_OPTIONS = (3, 5, 7, 10, 20, 50)

def sync_voice_params(streams: tuple, win_options: tuple) -> None:
    st.session_state["_voice_streams"] = tuple(streams)
    st.session_state["_voice_win_options"] = tuple(win_options)

def inject_voice_control() -> None:
    voice_html = r"""
    <script>
    (function() {
        let parentDoc = document;
        let parentWin = window;
        try {
            if (window.parent && window.parent.document) {
                parentDoc = window.parent.document;
                parentWin = window.parent;
            }
        } catch (e) {}

        if (parentDoc.getElementById('arena-voice-wrapper')) return;

        const wrapper = parentDoc.createElement('div');
        wrapper.id = 'arena-voice-wrapper';
        Object.assign(wrapper.style, {
            position: 'fixed', bottom: '42px', right: '12px', left: '12px',
            zIndex: '999999', display: 'flex', justifyContent: 'flex-end',
            alignItems: 'center', gap: '8px', pointerEvents: 'none'
        });

        const guide = parentDoc.createElement('div');
        guide.id = 'arena-voice-guide';
        guide.innerHTML = '💡 Say: <b>"Select Telugu"</b> • <b>"10 questions"</b> • <b>"Upload PDF"</b> • <b>"Team A option B"</b> • <b>"Reset"</b> • <b>"CSV"</b>';
        Object.assign(guide.style, {
            display: 'none', background: 'rgba(15, 23, 42, 0.94)', color: '#e2e8f0',
            border: '1px solid #38bdf8', borderRadius: '50px', padding: '6px 14px',
            fontSize: '12px', boxShadow: '0 4px 14px rgba(0,0,0,0.55)',
            pointerEvents: 'auto', maxWidth: '75vw', whiteSpace: 'nowrap',
            overflow: 'hidden', textOverflow: 'ellipsis'
        });

        const btn = parentDoc.createElement('button');
        btn.id = 'arena-voice-btn';
        btn.innerText = '🎙️ Voice: OFF';
        Object.assign(btn.style, {
            background: '#1e293b', color: '#f8fafc', border: '2px solid #38bdf8',
            borderRadius: '50px', padding: '7px 14px', fontWeight: '700',
            fontSize: '12px', cursor: 'pointer', boxShadow: '0 4px 14px rgba(0,0,0,0.55)',
            pointerEvents: 'auto', flexShrink: '0'
        });

        wrapper.appendChild(guide);
        wrapper.appendChild(btn);
        parentDoc.body.appendChild(wrapper);

        const defaultGuideHTML = guide.innerHTML;
        const SpeechRecognition = parentWin.SpeechRecognition || parentWin.webkitSpeechRecognition || window.SpeechRecognition || window.webkitSpeechRecognition;
        let recognition = null;
        let isListening = false;

        const wordMap = {
            "zero": "0", "one": "1", "won": "1", "two": "2", "to": "2", "too": "2",
            "three": "3", "tree": "3", "four": "4", "for": "4", "five": "5", "fine": "5",
            "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
            "eleven": "11", "twelve": "12", "thirteen": "13", "fourteen": "14",
            "fifteen": "15", "sixteen": "16", "seventeen": "17", "eighteen": "18",
            "nineteen": "19", "twenty": "20", "thirty": "30", "forty": "40",
            "fifty": "50", "hundred": "100", "minus ": "-", "negative ": "-"
        };

        function normalize(text) {
            let s = text.toLowerCase().trim().replace(/[.,!?]/g, "");
            for (const [w, d] of Object.entries(wordMap)) {
                s = s.replace(new RegExp("\\b" + w + "\\b", "g"), d);
            }
            return s;
        }

        const streamLabels = [
            "Brain Training - Logical Reasoning & IQ Puzzles",
            "Class 1 (Add & Subtract ≤ 10)",
            "Class 2-5 (Operations & Mult/Div)",
            "Class 6-8 (Percentages & Algebra)",
            "Class 9-10 (Quadratics, Coord Geometry & Trig)",
            "Inter - MPC (Calculus, Matrices & Trig)",
            "Inter - BiPC (Genetics, pH & Bio-Calculations)",
            "Inter - MEC / CEC (Commerce, Economics & Stats)",
            "Entrance - EAPCET / JEE (Vectors, Limits & Complex)",
            "Competitive - GATE (Engg Math & Aptitude)",
            "B.Tech - CSE / IT (Discrete Math, Binary & Big-O)",
            "B.Tech - ECE / EEE (Circuits, Signals & Laplace)",
            "B.Tech - Mechanical (Thermo, Fluids & Mechanics)",
            "B.Tech - Civil (Structures, Concrete & Geotech)",
            "Competitive - RRB / SSC / Banking Aptitude",
            "Bilingual Word Problems (Real-Life Bharat Math)",
            "B.Tech - AI & Data Science (ML Math & Neural Nets)",
            "Vedic Maths & Speed Calculation Tricks"
        ];

        const langLabels = [
            "English Only",
            "English + Telugu (తెలుగు)",
            "English + Hindi (हिन्दी)",
            "English + Tamil (தமிழ்)",
            "English + Kannada (ಕನ್ನಡ)",
            "English + Malayalam (മലയാളം)",
            "English + Marathi (मराठी)",
            "English + Bengali (বাংলা)",
            "English + Gujarati (ગુજરાતી)",
            "English + Punjabi (ਪੰਜਾਬੀ)",
            "English + Odia (ଓଡ଼ିଆ)"
        ];

        const winLabels = [
            "3 Questions / Team", "5 Questions / Team", "7 Questions / Team",
            "10 Questions / Team", "20 Questions / Team", "50 Questions / Team"
        ];

        const streamKeywords = [
            { keys: ["brain training", "brain", "iq", "logical", "puzzle"], idx: 0 },
            { keys: ["class 1", "1st class", "first class"], idx: 1 },
            { keys: ["class 2", "class 3", "class 4", "class 5", "2 to 5", "2-5"], idx: 2 },
            { keys: ["class 6", "class 7", "class 8", "6 to 8", "6-8"], idx: 3 },
            { keys: ["class 9", "class 10", "9 to 10", "9-10"], idx: 4 },
            { keys: ["mpc"], idx: 5 },
            { keys: ["bipc", "biology"], idx: 6 },
            { keys: ["mec", "cec", "commerce"], idx: 7 },
            { keys: ["eapcet", "jee", "entrance"], idx: 8 },
            { keys: ["gate"], idx: 9 },
            { keys: ["cse", "it", "computer"], idx: 10 },
            { keys: ["ece", "eee", "electronics", "electrical"], idx: 11 },
            { keys: ["mechanical", "mech"], idx: 12 },
            { keys: ["civil"], idx: 13 },
            { keys: ["rrb", "ssc", "banking", "aptitude"], idx: 14 },
            { keys: ["bilingual", "word problem", "bharat", "real life"], idx: 15 },
            { keys: ["ai", "data science", "ml", "neural"], idx: 16 },
            { keys: ["vedic", "speed calculation", "trick"], idx: 17 }
        ];

        const langKeywords = [
            { keys: ["telugu"], idx: 1 },
            { keys: ["hindi"], idx: 2 },
            { keys: ["tamil"], idx: 3 },
            { keys: ["kannada"], idx: 4 },
            { keys: ["malayalam"], idx: 5 },
            { keys: ["marathi"], idx: 6 },
            { keys: ["bengali", "bangla"], idx: 7 },
            { keys: ["gujarati"], idx: 8 },
            { keys: ["punjabi"], idx: 9 },
            { keys: ["odia", "oriya"], idx: 10 },
            { keys: ["english only", "only english", "english"], idx: 0 }
        ];

        const winOptions = new Array(3, 5, 7, 10, 20, 50);

        // Helper for Pro Mode st.selectbox dropdowns (🌐 Language & 🏆 Match Length)
        function selectProSelectbox(selectIndex, targetLabel) {
            const selects = Array.from(parentDoc.querySelectorAll('[data-baseweb="select"]'));
            const box = selects[selectIndex];
            if (!box) return false;
            box.click();
            setTimeout(() => {
                const opts = Array.from(parentDoc.querySelectorAll('li[role="option"]'));
                const found = opts.find(li => (li.innerText || "").trim().toLowerCase() === targetLabel.toLowerCase());
                if (found) found.click();
            }, 180);
            return true;
        }

        function selectStreamlitOption(boxIndex, optionIndex) {
            let targetText = null;
            if (boxIndex === 0) targetText = streamLabels[optionIndex];
            else if (boxIndex === 1) targetText = langLabels[optionIndex];
            else if (boxIndex === 2) targetText = winLabels[optionIndex];
            if (!targetText) return;

            const getPopovers = () => Array.from(parentDoc.querySelectorAll('button')).filter(b => {
                const txt = (b.innerText || "").trim();
                return txt.startsWith("📚") || txt.startsWith("🌐") || txt.startsWith("🎯");
            });

            const popovers = getPopovers();
            const trigger = popovers[boxIndex];

            // If Classic Mode popovers aren't present, use Pro Mode selectboxes
            if (!trigger) {
                if (boxIndex === 1) selectProSelectbox(0, langLabels[optionIndex]);
                else if (boxIndex === 2) selectProSelectbox(1, `${winOptions[optionIndex]} questions/team`);
                return;
            }

            trigger.click();
            setTimeout(() => {
                const match = Array.from(parentDoc.querySelectorAll('button')).find(
                    b => (b.innerText || "").trim() === targetText
                );
                if (match) {
                    match.click();

                    setTimeout(() => {
                        parentDoc.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', code: 'Escape', keyCode: 27, bubbles: true }));
                        const updatedTrigger = getPopovers()[boxIndex];
                        if (updatedTrigger && updatedTrigger.getAttribute('aria-expanded') === 'true') {
                            updatedTrigger.click();
                        }
                    }, 250);
                }
            }, 150);
        }

        if (SpeechRecognition) {
            recognition = new SpeechRecognition();
            recognition.continuous = true;
            recognition.interimResults = true;
            recognition.lang = 'en-IN';

            recognition.onstart = () => {
                guide.innerHTML = '🎤 <b>Mic active — speak now...</b>';
            };

            recognition.onerror = (e) => {
                guide.innerHTML = '⚠️ <b>Mic error: ' + e.error + '</b>';
            };

            recognition.onresult = (event) => {
                const lastResult = event.results[event.results.length - 1];
                const raw = lastResult[0].transcript;

                if (!lastResult.isFinal) {
                    guide.innerHTML = '👂 Hearing: <i>"' + raw.trim() + '..."</i>';
                    return;
                }

                let sp = normalize(raw);
                guide.innerHTML = '🗣️ Heard: <b>"' + raw.trim() + '"</b>';

                if (/classic mode/.test(sp)) {
                    for (let el of parentDoc.querySelectorAll('label, button, p')) {
                        if ((el.innerText || "").includes("Classic Mode")) { el.click(); break; }
                    }
                } else if (/pro mode|ai pro/.test(sp)) {
                    for (let el of parentDoc.querySelectorAll('label, button, p')) {
                        if ((el.innerText || "").includes("AI Pro Mode")) { el.click(); break; }
                    }
                } else if (/upload|pdf|image|photo|screenshot/.test(sp)) {
                    const summaries = Array.from(parentDoc.querySelectorAll('summary'));
                    const upSummary = summaries.find(s => (s.innerText || "").toLowerCase().includes("battle questions") || (s.innerText || "").toLowerCase().includes("upload exam"));
                    if (upSummary && upSummary.parentElement && !upSummary.parentElement.open) {
                        upSummary.click();
                    }
                    setTimeout(() => {
                        const fileInputs = Array.from(parentDoc.querySelectorAll('input[type="file"]'));
                        if (/image|photo|screenshot/.test(sp) && fileInputs[1]) {
                            fileInputs[1].click();
                        } else if (fileInputs[0]) {
                            fileInputs[0].click();
                        }
                    }, 250);
                } else if (/next question|next round|skip/.test(sp)) {
                    for (let b of parentDoc.querySelectorAll('button')) {
                        if ((b.innerText || "").toLowerCase().includes("next question")) { b.click(); break; }
                    }
                } else if (/reset|restart|new match|new game/.test(sp)) {
                    for (let b of parentDoc.querySelectorAll('button')) {
                        if ((b.innerText || "").toLowerCase().includes("reset")) { b.click(); break; }
                    }
                } else if (/csv|export|download|report|logs/.test(sp)) {
                    for (let b of parentDoc.querySelectorAll('button, a')) {
                        if ((b.innerText || "").toLowerCase().includes("csv")) { b.click(); break; }
                    }
                } else if (/question|match|round/.test(sp)) {
                    const qMatch = sp.match(/\b(3|5|7|10|20|50)\b/);
                    if (qMatch) {
                        const qIdx = winOptions.indexOf(parseInt(qMatch[1], 10));
                        if (qIdx !== -1) selectStreamlitOption(2, qIdx);
                    }
                } else {
                    let foundLangIdx = -1;
                    if (!/\b(team a|team alpha|team 1|team b|team omega|team 2|read|step|hint)\b/.test(sp)) {
                        for (let item of langKeywords) {
                            if (item.keys.some(k => sp.includes(k))) { foundLangIdx = item.idx; break; }
                        }
                    }

                    let foundIdx = -1;
                    if (foundLangIdx === -1 && !/\b(team a|team alpha|team 1|team b|team omega|team 2|answer|read|step|hint)\b/.test(sp)) {
                        const cleanStreamSp = sp.replace(/\b(select|choose|pick|open|change|switch|stream|dropdown|menu|to)\b/g, " ").trim();
                        for (let item of streamKeywords) {
                            if (item.keys.some(k => cleanStreamSp.includes(k))) { foundIdx = item.idx; break; }
                        }
                    }

                    if (foundLangIdx !== -1) {
                        selectStreamlitOption(1, foundLangIdx);
                    } else if (foundIdx !== -1) {
                        selectStreamlitOption(0, foundIdx);
                    } else {
                        let side = "any";
                        if (/team a|team alpha|alpha|left|blue|team 1/.test(sp)) {
                            side = "left";
                            sp = sp.replace(/team a|team alpha|alpha|left|blue|team 1/g, "");
                        } else if (/team b|team omega|omega|right|yellow|team 2/.test(sp)) {
                            side = "right";
                            sp = sp.replace(/team b|team omega|omega|right|yellow|team 2/g, "");
                        }

                        const wantsRead = /\b(read|speak|audio|voice|aloud|listen)\b/.test(sp);
                        const wantsAiStep = /\b(ai step|step|hint|explain|solution|help|tutor)\b/.test(sp);

                        sp = sp.replace(/\b(the|answer|is|equals|equal|option|choice|select|click)\b/g, "").trim();

                        const letterAliases = {
                            "a": "a)", "hey": "a)",
                            "b": "b)", "be": "b)", "bee": "b)",
                            "c": "c)", "see": "c)", "sea": "c)",
                            "d": "d)", "dee": "d)"
                        };
                        const targetPrefix = letterAliases[sp] || null;

                        const half = parentWin.innerWidth / 2;
                        for (let b of parentDoc.querySelectorAll('button')) {
                            if (b.id === 'arena-voice-btn') continue;
                            const lbl = (b.innerText || "").trim().toLowerCase();
                            if (!lbl || lbl.includes("reset") || lbl.includes("csv") || lbl.startsWith("📚") || lbl.startsWith("🌐") || lbl.startsWith("🎯")) continue;

                            const r = b.getBoundingClientRect();
                            if (r.width === 0 || r.height === 0) continue;

                            const isLeft = (r.left + r.width / 2) < half;
                            if (side === "left" && !isLeft) continue;
                            if (side === "right" && isLeft) continue;

                            if (wantsRead && lbl.includes("read")) {
                                b.click();
                                break;
                            }
                            if (wantsAiStep && lbl.includes("ai step")) {
                                b.click();
                                break;
                            }

                            const valueOnly = lbl.replace(/^[a-d]\)\s*/, "");
                            if (
                                (targetPrefix && lbl.startsWith(targetPrefix)) ||
                                valueOnly === sp ||
                                valueOnly.replace(/\s+/g, "") === sp.replace(/\s+/g, "")
                            ) {
                                b.click();
                                break;
                            }
                        }
                    }
                }

                setTimeout(() => { if (isListening) guide.innerHTML = defaultGuideHTML; }, 2200);
            };

            recognition.onend = () => {
                if (isListening) { try { recognition.start(); } catch (e) {} }
            };
        }

        async function startVoice() {
            if (!recognition) {
                alert("SpeechRecognition is not supported in this browser. Use Chrome or Edge.");
                return;
            }
            try {
                const stream = await parentWin.navigator.mediaDevices.getUserMedia({ audio: true });
                stream.getTracks().forEach(t => t.stop());
            } catch (err) {
                guide.style.display = 'block';
                guide.innerHTML = '⚠️ <b>Mic blocked:</b> ' + err.message;
                return;
            }
            isListening = true;
            try { recognition.start(); } catch (e) {}
            btn.style.background = '#059669';
            btn.style.borderColor = '#34d399';
            btn.innerText = '🎙️ Listening...';
            guide.style.display = 'block';
        }

        function stopVoice() {
            isListening = false;
            if (recognition) recognition.stop();
            btn.style.background = '#1e293b';
            btn.style.borderColor = '#38bdf8';
            btn.innerText = '🎙️ Voice: OFF';
            guide.style.display = 'none';
        }

        btn.onclick = () => { if (!isListening) startVoice(); else stopVoice(); };
    })();
    </script>
    """
    components.html(voice_html, height=1, width=1)
