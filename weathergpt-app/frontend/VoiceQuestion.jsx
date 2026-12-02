import React, {useEffect, useRef, useState} from 'react';
import {Mic, Square} from 'lucide-react';

export const initialQuestion = 'Should I irrigate this field? How much water should I apply, and when?';

const extensions = {webm:'audio/webm', wav:'audio/wav', m4a:'audio/mp4', mp4:'audio/mp4', ogg:'audio/ogg', mp3:'audio/mpeg', flac:'audio/flac'};

function release(session) {
  clearTimeout(session.timer);
  session.controller.abort();
  if (session.recorder) {
    session.recorder.onstop = null;
    session.recorder.onerror = null;
    session.recorder.ondataavailable = null;
    if (session.recorder.state !== 'inactive') session.recorder.stop();
  }
  session.stream?.getTracks().forEach(track => track.stop());
}

export default function VoiceQuestion({language, value, setValue, disabled, onBusy}) {
  const active = useRef(null);
  const upload = useRef(null);
  const editor = useRef(null);
  const [phase, setPhase] = useState('idle');
  const [message, setMessage] = useState('');

  useEffect(() => () => {
    const session = active.current;
    active.current = null;
    if (session) release(session);
    onBusy(false);
  }, [onBusy]);

  function begin(nextPhase) {
    const session = {controller:new AbortController(), draft:value, language};
    active.current = session;
    setMessage('');
    setPhase(nextPhase);
    onBusy(true);
    return session;
  }

  function finish(session, notice = '') {
    if (active.current !== session) return;
    active.current = null;
    release(session);
    setPhase('idle');
    onBusy(false);
    setMessage(notice);
  }

  async function transcribe(session, clip, type) {
    if (active.current !== session) return;
    setPhase('processing');
    try {
      if (!clip.size) throw new Error('The clip was empty. Try recording again.');
      if (clip.size > 5 * 1024 * 1024) throw new Error('Choose a clip under 5 MB.');
      const response = await fetch('/api/speech/transcribe?language=' + session.language, {
        method:'POST', headers:{'Content-Type':type}, body:clip, signal:session.controller.signal,
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Transcription failed. Try again.');
      if (active.current !== session) return;
      const draft = session.draft === initialQuestion ? '' : session.draft.trimEnd();
      const next = [draft, data.text].filter(Boolean).join(' ');
      if (next.length > 3000) throw new Error('The question exceeds 3,000 characters. Shorten the draft or record a shorter clip.');
      setValue(next);
      finish(session, 'Check the transcript before submitting.');
      editor.current?.focus();
    } catch (err) {
      finish(session, err instanceof TypeError ? 'Could not reach WeatherGPT. Your draft is saved in the question box.' : err.message);
    }
  }

  async function record() {
    if (active.current || disabled) return;
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setMessage('Microphone recording needs a supported browser on localhost or HTTPS. You can also upload a clip.');
      return;
    }
    const session = begin('permission');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({audio:true});
      if (active.current !== session) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      session.stream = stream;
      const mimeType = ['audio/webm;codecs=opus','audio/mp4','audio/ogg;codecs=opus'].find(type => MediaRecorder.isTypeSupported(type));
      if (!mimeType) throw new Error('This browser cannot record a supported audio format. Upload a clip instead.');
      const recorder = new MediaRecorder(stream, {mimeType, audioBitsPerSecond:48000});
      session.recorder = recorder;
      const chunks = [];
      recorder.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
      recorder.onerror = () => finish(session, 'The microphone stopped unexpectedly. Try again.');
      recorder.onstop = () => {
        clearTimeout(session.timer);
        stream.getTracks().forEach(track => track.stop());
        transcribe(session, new Blob(chunks, {type:mimeType}), mimeType);
      };
      recorder.start();
      session.timer = setTimeout(() => { if (recorder.state === 'recording') recorder.stop(); }, 60000);
      setPhase('recording');
    } catch (err) {
      const hints = {NotAllowedError:'Allow microphone access in your browser, or upload a clip.',NotFoundError:'No microphone was found. You can upload a clip instead.',NotReadableError:'The microphone is busy. Close the other recording app or upload a clip.'};
      finish(session, hints[err.name] || err.message);
    }
  }

  const busy = phase !== 'idle';
  return <>
    <textarea ref={editor} aria-label="Your question" value={value} readOnly={busy}
      onChange={e=>setValue(e.target.value)} placeholder="Ask about irrigation…" maxLength={3000}/>
    <div className="voice-question">
      {phase === 'recording' ? <button className="button" type="button" onClick={() => {
        const recorder = active.current?.recorder;
        if (recorder?.state === 'recording') recorder.stop();
      }}><Square size={15}/> Stop and transcribe</button> : !busy && <button className="button" type="button" disabled={disabled} onClick={record}><Mic size={17}/> Dictate question</button>}
      {!busy && <button className="text-link" type="button" disabled={disabled} onClick={()=>upload.current?.click()}>Upload audio</button>}
      {busy && <button className="text-link" type="button" onClick={()=>finish(active.current, 'Cancelled.')}>Cancel</button>}
      <input ref={upload} hidden type="file" accept=".wav,.mp3,.webm,.ogg,.mp4,.m4a,.flac" onChange={e=>{
        const clip = e.target.files?.[0];
        e.target.value = '';
        if (!clip || active.current || disabled) return;
        const type = extensions[clip.name.split('.').pop().toLowerCase()];
        if (!type) { setMessage('Choose a supported audio clip.'); return; }
        transcribe(begin('processing'), clip, type);
      }}/>
    </div>
    <p className="muted-small" role="status">{phase==='recording'?'Recording… stops at one minute.':phase==='permission'?'Waiting for microphone permission…':phase==='processing'?'Transcribing your question…':message || ('Audio is sent to Groq for ' + (language==='hi'?'Hindi':'English') + ' transcription.')}</p>
  </>;
}
