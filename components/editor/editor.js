
/**
 * OSMDを使用した楽譜表示・編集コンポーネント
 *
 * ・MusicXMLの表示
 * ・音符と符頭の対応付け
 * ・指番号の編集
 * ・フレーズの範囲選択
 * ・修正情報のPython側への送信
 */

const OSMD_URL =
    "https://cdn.jsdelivr.net/npm/opensheetmusicdisplay@1.9.5/build/opensheetmusicdisplay.min.js";

const SVG_NS = "http://www.w3.org/2000/svg";
const SELECTED_COLOR = "blue";
const PHRASE_COLOR = "#B8DDF5";
const PHRASE_OPACITY = 0.3;
const PHRASE_PADDING = 8;


// OSMDの読み込み

async function loadOSMD() {
    if (window.opensheetmusicdisplay) {
        return;
    }

    await new Promise((resolve, reject) => {
        const script = document.createElement("script");

        script.src = OSMD_URL;
        script.onload = resolve;
        script.onerror = () => reject(
            new Error("OSMDの読み込みに失敗しました")
        );

        document.head.appendChild(script);
    });
}


// 符頭の色変更

function setHeadColor(head, color = "") {
    if (!head) return;

    head.style.fill = color;

    head.querySelectorAll("path").forEach(path => {
        path.style.fill = color;
    });
}


function selectPhraseHead(head) {
    head.classList.add("phrase-selected-head");
    setHeadColor(head, SELECTED_COLOR);
}


function clearPhraseHighlights(scoreElement) {
    scoreElement
        .querySelectorAll(".phrase-selected-head")
        .forEach(head => {
            setHeadColor(head);
            head.classList.remove("phrase-selected-head");
        });

    scoreElement
        .querySelectorAll(".phrase-highlight")
        .forEach(rect => rect.remove());
}


// OSMD内部の音符の検索

function findVoiceEntry(osmd, vexflowId) {
    for (const row of osmd.GraphicSheet.measureList) {
        for (const measure of row) {
            if (!measure) continue;

            for (const staffEntry of measure.staffEntries) {
                for (const voiceEntry of staffEntry.graphicalVoiceEntries) {
                    const vfNote = voiceEntry.mVexFlowStaveNote;

                    if (vfNote?.attrs?.id === vexflowId) {
                        return {
                            measure,
                            voiceEntry
                        };
                    }
                }
            }
        }
    }

    return null;
}


// 符頭と音符の対応付け

function getCenterY(element) {
    const rect = element.getBoundingClientRect();

    return rect.top + rect.height / 2;
}


function getClickedNote(notehead, staveNote, voiceEntry) {
    // 符頭を画面上の高い位置から並べる
    const heads = Array.from(
        staveNote.querySelectorAll(".vf-notehead")
    ).sort(
        (a, b) => getCenterY(a) - getCenterY(b)
    );

    // OSMD内部の音符を高音から低音の順に並べる
    const notes = [...voiceEntry.notes].sort(
        (a, b) =>
            b.sourceNote.halfTone - a.sourceNote.halfTone
    );

    const index = heads.indexOf(notehead);

    if (index < 0 || heads.length !== notes.length) {
        console.warn("符頭と音符の対応付けに失敗しました");
        return null;
    }

    const graphicalNote = notes[index];

    if (!graphicalNote) {
        return null;
    }

    return {
        sourceNote: graphicalNote.sourceNote,
        notes,
        index
    };
}


// 指番号の取得

function getFingeringValues(voiceEntry) {
    const text = voiceEntry.notes
        .map(note => note.sourceNote?.Fingering?.value)
        .find(value =>
            value !== undefined && value !== null
        );

    return String(text ?? "")
        .split(/\r?\n/)
        .map(value => value.trim());
}


function getOriginalFinger(fingers, notes, index) {
    if (
        fingers.length !== notes.length ||
        index < 0 ||
        !/^[0-4]$/.test(fingers[index])
    ) {
        return null;
    }

    return Number(fingers[index]);
}


// 音符の識別情報の取得

function getNoteInfo(sourceNote, measure, finger) {
    const voiceEntry = sourceNote.voiceEntry;

    const measureStart = voiceEntry
        ?.parentSourceStaffEntry
        ?.verticalContainerParent
        ?.parentMeasure
        ?.absoluteTimestamp
        ?.realValue;

    const noteStart = voiceEntry?.Timestamp?.realValue;

    // music21の四分音符単位に変換
    const offset = (measureStart + noteStart) * 4;

    return {
        partId: voiceEntry?.ParentVoice?.parent?.idString,
        voiceId: voiceEntry?.ParentVoice?.voiceId,
        measureNumber: measure.measureNumber,
        offset,
        midi: sourceNote.halfTone + 12,
        fingering: finger
    };
}


// フレーズ選択範囲の背景表示

function getStaffRects(svg) {
    return Array.from(
        svg.querySelectorAll(".staffline")
    ).map(
        element => element.getBoundingClientRect()
    ).sort(
        (a, b) => a.top - b.top
    );
}


function findStaffIndex(staves, y) {
    let closestIndex = -1;
    let minDistance = Infinity;

    staves.forEach((rect, index) => {
        const distance = Math.max(
            rect.top - y,
            0,
            y - rect.bottom
        );

        if (distance < minDistance) {
            minDistance = distance;
            closestIndex = index;
        }
    });

    return closestIndex;
}


function createSvgConverter(svg) {
    const matrix = svg.getScreenCTM();

    if (!matrix) {
        return null;
    }

    const inverse = matrix.inverse();
    const point = svg.createSVGPoint();

    return function(x, y) {
        point.x = x;
        point.y = y;

        return point.matrixTransform(inverse);
    };
}


function drawHighlight(svg, toSvg, left, right, top, bottom) {
    const p1 = toSvg(left, top);
    const p2 = toSvg(right, bottom);

    const rect = document.createElementNS(
        SVG_NS,
        "rect"
    );

    rect.setAttribute("x", Math.min(p1.x, p2.x));
    rect.setAttribute("y", Math.min(p1.y, p2.y));
    rect.setAttribute("width", Math.abs(p2.x - p1.x));
    rect.setAttribute("height", Math.abs(p2.y - p1.y));
    rect.setAttribute("rx", "6");

    rect.setAttribute("fill", PHRASE_COLOR);
    rect.setAttribute("fill-opacity", PHRASE_OPACITY);
    rect.setAttribute("pointer-events", "none");

    rect.classList.add("phrase-highlight");

    svg.insertBefore(rect, svg.firstChild);
}


function highlightPhraseRange(startHead, endHead) {
    const startSvg = startHead.closest("svg");
    const endSvg = endHead.closest("svg");
    const scoreElement = startHead.closest("#score");

    if (!startSvg || !endSvg || !scoreElement) {
        return;
    }

    const pages = Array.from(
        scoreElement.querySelectorAll("svg")
    );

    const startPage = pages.indexOf(startSvg);
    const endPage = pages.indexOf(endSvg);

    if (startPage < 0 || endPage < startPage) {
        return;
    }

    scoreElement.querySelectorAll(".phrase-highlight").forEach(
        rect => rect.remove()
    );

    const startRect = startHead.getBoundingClientRect();
    const endRect = endHead.getBoundingClientRect();

    // ページごとに選択範囲を描画
    for (let p = startPage; p <= endPage; p++) {
        const svg = pages[p];
        const staves = getStaffRects(svg);
        const toSvg = createSvgConverter(svg);

        if (!toSvg || staves.length === 0) {
            continue;
        }

        const startIndex = p === startPage
            ? findStaffIndex(staves, getCenterY(startHead))
            : 0;

        const endIndex = p === endPage
            ? findStaffIndex(staves, getCenterY(endHead))
            : staves.length - 1;

        if (startIndex < 0 || endIndex < startIndex) {
            continue;
        }

        for (let i = startIndex; i <= endIndex; i++) {
            const staff = staves[i];

            const left =
                p === startPage && i === startIndex
                    ? startRect.left - PHRASE_PADDING
                    : staff.left;

            const right =
                p === endPage && i === endIndex
                    ? endRect.right + PHRASE_PADDING
                    : staff.right;

            drawHighlight(
                svg,
                toSvg,
                left,
                right,
                staff.top - PHRASE_PADDING,
                staff.bottom + PHRASE_PADDING
            );
        }
    }
}


// 指番号の更新

function updateFingering(sourceNote, chordInfo, newFinger) {
    const isChord =
        chordInfo && chordInfo.notes.length > 1;

    if (
        isChord &&
        chordInfo.fingers.length === chordInfo.notes.length
    ) {
        // 重音内の選択した音符だけを変更する
        chordInfo.fingers[chordInfo.index] = newFinger;

        const owner = chordInfo.notes.find(
            note => note.sourceNote?.Fingering
        );

        if (owner) {
            owner.sourceNote.Fingering.value =
                chordInfo.fingers.join("\n");
        }

        return;
    }

    // 単音、または既存の個別指番号を変更する
    if (!sourceNote.Fingering) {
        if (isChord) {
            console.warn("重音の指番号データを取得できません");
            return false;
        }

        sourceNote.Fingering = {
            value: newFinger
        };
    } else {
        sourceNote.Fingering.value = newFinger;
    }

    return true;
}


// 修正情報の管理

function isSameNote(a, b) {
    return (
        a.partId === b.partId &&
        a.voiceId === b.voiceId &&
        a.measureNumber === b.measureNumber &&
        a.offset === b.offset &&
        a.midi === b.midi
    );
}


function saveEditedNote(editedNotes, noteInfo, newFinger) {
    const before = noteInfo.fingering;

    const editedNote = {
        ...noteInfo,

        before_fingering:
            before === null || before === undefined
                ? null
                : Number(before),

        fingering: Number(newFinger)
    };

    const index = editedNotes.findIndex(
        note => isSameNote(note, editedNote)
    );

    if (index >= 0) {
        // 最初の修正前指番号を保持
        editedNote.before_fingering =
            editedNotes[index].before_fingering;

        editedNotes[index] = editedNote;
    } else {
        editedNotes.push(editedNote);
    }
}


// コンポーネントの初期化

export default async function(component) {
    const {
        data,
        parentElement,
        setStateValue
    } = component;

    // 古いイベントリスナーの解除
    parentElement.editorEventController?.abort();

    const eventController = new AbortController();
    parentElement.editorEventController = eventController;

    const eventOptions = {
        signal: eventController.signal
    };


    const xml = data?.musicxml;

    if (!xml) {
        return;
    }

    // 閲覧専用モード
    const readOnly = data?.readOnly === true;

    // カラム幅に合わせた縮小表示
    const fitToWidth = data?.fitToWidth ?? readOnly;

    for (const selector of ["#edit-mode-container", "#note-info"]) {
        const element = parentElement.querySelector(selector);

        if (element) {
            element.hidden = readOnly;
        }
    }

    await loadOSMD();

    const scoreElement = parentElement.querySelector("#score");

    if (!scoreElement) {
        console.error("楽譜表示領域が見つかりません");
        return;
    }

    const osmd =
        new window.opensheetmusicdisplay.OpenSheetMusicDisplay(
            scoreElement,
            {
                autoResize: !fitToWidth,
                backend: "svg",
                ...(fitToWidth ? { pageFormat: "A4_P" } : {})
            }
        );

    // 楽譜の描画と表示幅の調整
    function renderScore() {
        if (fitToWidth) {
            scoreElement.style.width = "1000px";
            scoreElement.style.maxWidth = "none";
        }

        scoreElement.querySelectorAll(".score-page-label").forEach(
            label => label.remove()
        );

        osmd.render();

        if (fitToWidth) {
            scoreElement.style.width = "100%";
            scoreElement.style.maxWidth = "100%";

            const pages = Array.from(
                scoreElement.querySelectorAll("svg")
            );

            for (const [index, svg] of pages.entries()) {
                const width = svg.width.baseVal.value;
                const height = svg.height.baseVal.value;

                if (!svg.hasAttribute("viewBox") && width > 0 && height > 0) {
                    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
                }

                svg.style.width = "100%";
                svg.style.maxWidth = "100%";
                svg.style.height = "auto";
                svg.style.display = "block";
                svg.style.boxSizing = "border-box";
                svg.style.border = "1px solid #d1d5db";
                svg.style.marginBottom = "24px";

                // ページ番号の表示
                const label = document.createElement("div");

                label.className = "score-page-label";
                label.textContent =
                    `${index + 1} / ${pages.length} ページ`;

                label.style.textAlign = "center";
                label.style.fontSize = "12px";
                label.style.opacity = "0.7";
                label.style.margin = "8px 0";

                svg.parentNode.insertBefore(label, svg);
            }
        }
    }

    if (fitToWidth) {
        scoreElement.style.width = "1000px";
        scoreElement.style.maxWidth = "none";
    }

    await osmd.load(xml);
    renderScore();

    // 保存済みの修正情報
    const pendingEdits = Array.isArray(data?.pendingEdits)
        ? data.pendingEdits
        : [];

    // 修正済みの指番号を復元
    function restorePendingEdits() {
        if (pendingEdits.length === 0) {
            return;
        }

        for (const row of osmd.GraphicSheet.measureList) {
            for (const measure of row) {
                if (!measure) continue;

                for (const staffEntry of measure.staffEntries) {
                    for (const voiceEntry of staffEntry.graphicalVoiceEntries) {

                        const notes = [...voiceEntry.notes].sort(
                            (a, b) =>
                                b.sourceNote.halfTone -
                                a.sourceNote.halfTone
                        );

                        for (let index = 0; index < notes.length; index++) {
                            const sourceNote = notes[index].sourceNote;

                            const fingers = getFingeringValues(voiceEntry);

                            const originalFinger = getOriginalFinger(
                                fingers,
                                notes,
                                index
                            );

                            const noteInfo = getNoteInfo(
                                sourceNote,
                                measure,
                                originalFinger
                            );

                            const edit = pendingEdits.find(
                                item => isSameNote(item, noteInfo)
                            );

                            if (!edit) continue;

                            updateFingering(
                                sourceNote,
                                {
                                    notes,
                                    fingers: [...fingers],
                                    index
                                },
                                String(edit.fingering)
                            );
                        }
                    }
                }
            }
        }

        renderScore();
    }

    restorePendingEdits();

    // 閲覧時は編集処理を省略
    if (readOnly) {
        return;
    }

    // HTML要素
    const fingerSelect =
        parentElement.querySelector("#finger-select");

    const measureNumber =
        parentElement.querySelector("#measure-number");

    const notePitch =
        parentElement.querySelector("#note-pitch");

    const editModeRadios =
        parentElement.querySelectorAll(
            'input[name="edit-mode"]'
        );

    const clearPhraseButton =
        parentElement.querySelector(
            "#clear-phrase-selection"
        );

    // 通常編集の状態
    let selectedSourceNote = null;
    let selectedNotehead = null;
    let selectedNoteInfo = null;
    let selectedChordInfo = null;

    // フレーズ選択の状態
    let phraseSelectionMode = false;
    let phraseStartNote = null;
    let phraseStartHead = null;
    let selectedPhraseRange = null;

    // 指番号の修正情報
    const editedNotes = pendingEdits.map(
        note => ({ ...note })
    );


    // フレーズ選択の解除

    function clearPhraseSelection() {
        clearPhraseHighlights(scoreElement);

        phraseStartNote = null;
        phraseStartHead = null;
        selectedPhraseRange = null;
    }


    // フレーズの開始音・終了音の選択

    function selectPhrase(noteInfo, notehead) {
        const clickedNote = { ...noteInfo };

        // 開始音の選択
        if (phraseStartNote === null) {
            clearPhraseSelection();

            phraseStartNote = clickedNote;
            phraseStartHead = notehead;

            selectPhraseHead(notehead);

            return;
        }

        // 同一パート・同一声部であることを確認
        const sameVoice =
            phraseStartNote.partId === clickedNote.partId &&
            phraseStartNote.voiceId === clickedNote.voiceId;

        // 終了音が開始音より後にあることを確認
        const validOrder =
            clickedNote.offset > phraseStartNote.offset;

        if (!sameVoice || !validOrder) {
            console.warn(
                "選択できない範囲です。開始音から選び直してください。"
            );

            clearPhraseSelection();

            return;
        }

        // フレーズ範囲の背景と終了音を表示
        if (phraseStartHead) {
            highlightPhraseRange(
                phraseStartHead,
                notehead
            );
        }

        selectPhraseHead(notehead);

        selectedPhraseRange = {
            start: { ...phraseStartNote },
            end: { ...clickedNote }
        };

        // 次のフレーズを選択できるようにする
        phraseStartNote = null;
        phraseStartHead = null;
    }


    // 通常編集時の音符情報の表示

    // 指番号入力ポップアップ
    parentElement.querySelector("#finger-popup")?.remove();

    const fingerPopup = document.createElement("div");

    fingerPopup.id = "finger-popup";
    fingerPopup.hidden = true;

    for (let finger = 0; finger <= 4; finger++) {
        const button = document.createElement("button");

        button.type = "button";
        button.textContent = String(finger);
        button.dataset.finger = String(finger);

        button.addEventListener("click", event => {
            event.stopPropagation();
            applyFinger(String(finger));
        }, eventOptions);

        fingerPopup.appendChild(button);
    }

    scoreElement.appendChild(fingerPopup);

    // 入力ポップアップの表示
    function showFingerPopup(notehead, currentFinger) {
        if (phraseSelectionMode) return;

        if (!fingerPopup.isConnected) {
            scoreElement.appendChild(fingerPopup);
        }

        fingerPopup.hidden = false;

        fingerPopup.querySelectorAll("button").forEach(button => {
            button.classList.toggle(
                "is-current",
                currentFinger !== null &&
                button.dataset.finger === String(currentFinger)
            );
        });

        const noteRect = notehead.getBoundingClientRect();
        const scoreRect = scoreElement.getBoundingClientRect();

        const popupWidth = fingerPopup.offsetWidth;
        const popupHeight = fingerPopup.offsetHeight;

        const centerX =
            noteRect.left - scoreRect.left +
            scoreElement.scrollLeft +
            noteRect.width / 2;

        const maxLeft = Math.max(
            4,
            scoreElement.clientWidth - popupWidth - 4
        );

        const left = Math.max(
            4,
            Math.min(centerX - popupWidth / 2, maxLeft)
        );

        let top =
            noteRect.top - scoreRect.top +
            scoreElement.scrollTop -
            popupHeight - 10;

        if (
            top < 0 ||
            noteRect.top - popupHeight - 10 < 0
        ) {
            top =
                noteRect.bottom - scoreRect.top +
                scoreElement.scrollTop + 10;
        }

        fingerPopup.style.left = `${left}px`;
        fingerPopup.style.top = `${top}px`;

        scoreElement.focus({ preventScroll: true });
    }

    // 通常編集の選択解除
    function clearNoteSelection() {
        fingerPopup.hidden = true;

        if (selectedNotehead) {
            setHeadColor(selectedNotehead);
        }

        selectedSourceNote = null;
        selectedNotehead = null;
        selectedNoteInfo = null;
        selectedChordInfo = null;

        fingerSelect.disabled = true;
        fingerSelect.value = "";

        measureNumber.textContent = "-";
        notePitch.textContent = "-";
    }

    function showSelectedNote(noteInfo, notehead) {
        measureNumber.textContent = noteInfo.measureNumber;
        notePitch.textContent = noteInfo.midi;

        fingerSelect.disabled = false;
        fingerSelect.value = noteInfo.fingering ?? "";

        if (
            selectedNotehead &&
            selectedNotehead !== notehead
        ) {
            setHeadColor(selectedNotehead);
        }

        setHeadColor(notehead, SELECTED_COLOR);

        selectedNotehead = notehead;

        showFingerPopup(
            notehead,
            noteInfo.fingering
        );
    }


    // 楽譜上の音符をクリックしたときの処理

    function handleNoteClick(event) {
        const notehead = event.target.closest(".vf-notehead");

        if (fingerPopup.contains(event.target)) {
            return;
        }

        if (!notehead) {
            clearNoteSelection();
            return;
        }

        const staveNote = notehead.closest(".vf-stavenote");

        if (!staveNote) return;

        const vexflowId = staveNote.id.replace(/^vf-/, "");

        const entry = findVoiceEntry(osmd, vexflowId);

        if (!entry) {
            console.warn("対応する音符が見つかりません");
            return;
        }

        const { measure, voiceEntry } = entry;

        const clicked = getClickedNote(
            notehead,
            staveNote,
            voiceEntry
        );

        if (!clicked) return;

        const {
            sourceNote,
            notes,
            index
        } = clicked;

        const fingers = getFingeringValues(voiceEntry);

        const originalFinger = getOriginalFinger(
            fingers,
            notes,
            index
        );

        const noteInfo = getNoteInfo(
            sourceNote,
            measure,
            originalFinger
        );

        // フレーズ選択モード
        if (phraseSelectionMode) {
            selectPhrase(noteInfo, notehead);
            return;
        }

        // 通常編集モード
        selectedSourceNote = sourceNote;
        selectedNoteInfo = noteInfo;

        selectedChordInfo = {
            notes,
            fingers: [...fingers],
            index
        };

        showSelectedNote(noteInfo, notehead);
    }


    // 指番号の変更

    function applyFinger(newFinger) {
        if (!selectedSourceNote || !selectedNoteInfo) {
            return;
        }

        if (!/^[0-4]$/.test(newFinger)) {
            return;
        }

        const updated = updateFingering(
            selectedSourceNote,
            selectedChordInfo,
            newFinger
        );

        if (updated === false) {
            return;
        }

        saveEditedNote(
            editedNotes,
            selectedNoteInfo,
            newFinger
        );

        // 修正情報をPython側へ送信
        clearNoteSelection();
        clearPhraseSelection();

        renderScore();

        if (!fingerPopup.isConnected) {
            scoreElement.appendChild(fingerPopup);
        }


        setStateValue(
            "edited_notes",
            editedNotes.map(note => ({ ...note }))
        );
    }


    // イベントの登録

    editModeRadios.forEach(radio => {
        radio.addEventListener("change", event => {
            phraseSelectionMode =
                event.target.value === "phrase";

            clearNoteSelection();
            clearPhraseSelection();
        }, eventOptions);
    });

    clearPhraseButton?.addEventListener(
        "click",
        clearPhraseSelection,
        eventOptions
    );

    scoreElement.addEventListener(
        "click",
        handleNoteClick,
        eventOptions
    );

    fingerSelect.addEventListener(
        "change",
        event => applyFinger(event.target.value),
        eventOptions
    );

    scoreElement.tabIndex = 0;

    scoreElement.addEventListener("keydown", event => {
        if (phraseSelectionMode || !selectedNoteInfo) {
            return;
        }

        if (event.key === "Escape") {
            event.preventDefault();
            clearNoteSelection();
            return;
        }

        if (/^[0-4]$/.test(event.key)) {
            event.preventDefault();
            event.stopImmediatePropagation();

            if (event.repeat) {
                return;
            }

            applyFinger(event.key);
        }
    }, eventOptions);
}
