// src/App.jsx
import React, { useState, useRef } from 'react';
import './App.css';

function App() {
  const [status, setStatus] = useState('ready'); // ready, listening, processing
  const [result, setResult] = useState(null);
  
  const mediaRecorder = useRef(null);
  const audioChunks = useRef([]);
  const timerRef = useRef(null);
  const isCancelled = useRef(false); // Flag to track if user manually stopped

  const handleToggle = () => {
    if (status === 'ready' || status === 'result') {
      startRecognition();
    } else if (status === 'listening') {
      stopRecognition(true); // true = user cancelled manually
    }
  };

  const startRecognition = async () => {
    try {
      setStatus('listening');
      setResult(null);
      isCancelled.current = false;

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaRecorder.current = new MediaRecorder(stream);
      audioChunks.current = [];

      mediaRecorder.current.ondataavailable = (e) => {
        if (e.data.size > 0) audioChunks.current.push(e.data);
      };

      mediaRecorder.current.onstop = async () => {
        // Stop all tracks to release microphone
        stream.getTracks().forEach(track => track.stop());

        // If user cancelled, reset and do NOT send to server
        if (isCancelled.current) {
          setStatus('ready');
          return;
        }

        setStatus('processing');
        const blob = new Blob(audioChunks.current, { type: 'audio/wav' });
        await sendToBackend(blob);
      };

      mediaRecorder.current.start();

      // Auto-stop after 7 seconds
      timerRef.current = setTimeout(() => {
        if (mediaRecorder.current && mediaRecorder.current.state === 'recording') {
          stopRecognition(false); // false = auto-stop (not cancelled)
        }
      }, 7000);

    } catch (err) {
      console.error("Microphone access denied:", err);
      setStatus('ready');
      setResult("Microphone Error");
    }
  };

  const stopRecognition = (cancelled) => {
    if (timerRef.current) clearTimeout(timerRef.current);
    
    isCancelled.current = cancelled;
    
    if (mediaRecorder.current && mediaRecorder.current.state === 'recording') {
      mediaRecorder.current.stop(); // This triggers onstop
    }
  };

  const sendToBackend = async (blob) => {
    const formData = new FormData();
    formData.append('file', blob);

    try {
      const res = await fetch('/api/identify', { method: 'POST', body: formData });
      const data = await res.json();
      
      if (data.song) {
        setResult(data.song);
      } else {
        setResult("Could not identify");
      }
    } catch (error) {
      setResult("Server Error");
    } finally {
      setStatus('ready');
    }
  };

  return (
    <div className="app-container">
      
      {/* Main Interaction Button */}
      <div 
        className={`shazam-btn ${status}`} 
        onClick={handleToggle}
      >
        <div className="inner-circle">
          <div className="icon">
            {status === 'listening' ? 'II' : '♫'} 
          </div>
          <div className="status-text">
            {status === 'listening' ? 'Stop' : status === 'processing' ? 'Thinking...' : 'Listen'}
          </div>
        </div>
      </div>

      {/* Result Card */}
      {result && (
        <div className="result-card">
          <h2>Detected Song</h2>
          <h1>{result}</h1>
        </div>
      )}
      
    </div>
  );
}

export default App;