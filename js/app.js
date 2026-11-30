// Sahaj Dak (Wayword) Common Audio & Sync Client

const SPEECH_LANG_MAP = {
  en: 'en-IN',
  hi: 'hi-IN',
  te: 'te-IN',
  ta: 'ta-IN',
  kn: 'kn-IN',
};

// 1. Text to Speech
function speak(text, lang = 'en') {
  if (!window.speechSynthesis || !text) return;
  window.speechSynthesis.cancel();

  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = SPEECH_LANG_MAP[lang] || 'en-IN';
  utterance.rate = 0.95;

  const voices = window.speechSynthesis.getVoices();
  const targetVoice = voices.find(v => v.lang === utterance.lang || v.lang.startsWith(lang));
  if (targetVoice) utterance.voice = targetVoice;

  window.speechSynthesis.speak(utterance);
}

// 2. Audio Level Analyzer & Silence Watchdog
class VoiceAssistantRecorder {
  constructor(options = {}) {
    this.mediaStream = null;
    this.mediaRecorder = null;
    this.audioChunks = [];
    this.isRecording = false;
    this.audioContext = null;
    this.analyser = null;
    this.silenceCheckInterval = null;
    this.consecutiveSilences = 0;
    this.hasSpoken = false;

    this.onLevel = options.onLevel || (() => {});
    this.onTranscript = options.onTranscript || (() => {});
    this.onSilenceTimeout = options.onSilenceTimeout || (() => {});
    this.onAutoRevealTyping = options.onAutoRevealTyping || (() => {});
  }

  async start(lang = 'en', maxDurationSec = 20) {
    if (this.isRecording) return;
    this.audioChunks = [];
    this.hasSpoken = false;

    try {
      this.mediaStream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true }
      });

      this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
      const source = this.audioContext.createMediaStreamSource(this.mediaStream);
      this.analyser = this.audioContext.createAnalyser();
      this.analyser.fftSize = 256;
      source.connect(this.analyser);

      const dataArray = new Uint8Array(this.analyser.frequencyBinCount);
      let silenceSeconds = 0;

      this.silenceCheckInterval = setInterval(() => {
        if (!this.isRecording) return;
        this.analyser.getByteFrequencyData(dataArray);
        let sum = 0;
        for (let i = 0; i < dataArray.length; i++) sum += dataArray[i];
        const avg = sum / dataArray.length;
        const levelPct = Math.min(100, Math.round((avg / 128) * 100));
        this.onLevel(levelPct);

        if (avg > 12) {
          this.hasSpoken = true;
          silenceSeconds = 0;
        } else {
          silenceSeconds += 0.5;
          if (silenceSeconds >= 4 && !this.hasSpoken) {
            this.consecutiveSilences++;
            this.stop();
            speak("I couldn't hear you, please try again", lang);
            this.onSilenceTimeout();
            if (this.consecutiveSilences >= 2) {
              this.onAutoRevealTyping();
            }
          }
        }
      }, 500);

      this.mediaRecorder = new MediaRecorder(this.mediaStream);
      this.mediaRecorder.ondataavailable = e => {
        if (e.data && e.data.size > 0) this.audioChunks.push(e.data);
      };
      this.mediaRecorder.start(250);
      this.isRecording = true;

      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (SpeechRecognition) {
        try {
          this.recognition = new SpeechRecognition();
          this.recognition.lang = SPEECH_LANG_MAP[lang] || 'en-IN';
          this.recognition.continuous = true;
          this.recognition.interimResults = true;
          this.recognition.onresult = event => {
            let fullText = '';
            for (let i = 0; i < event.results.length; i++) {
              fullText += event.results[i][0].transcript;
            }
            if (fullText.trim().length > 0) {
              this.hasSpoken = true;
              this.consecutiveSilences = 0;
            }
            this.onTranscript(fullText);
          };
          this.recognition.start();
        } catch (e) {
          console.warn("SpeechRecognition notice:", e);
        }
      }

      setTimeout(() => {
        if (this.isRecording) this.stop();
      }, maxDurationSec * 1000);

    } catch (err) {
      console.warn("Microphone not available, falling back to manual typing:", err);
      this.onAutoRevealTyping();
    }
  }

  stop() {
    if (!this.isRecording) return Promise.resolve(null);
    this.isRecording = false;

    if (this.silenceCheckInterval) clearInterval(this.silenceCheckInterval);
    if (this.onLevel) this.onLevel(0);

    if (this.recognition) {
      try { this.recognition.stop(); } catch (e) {}
    }

    return new Promise(resolve => {
      if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
        this.mediaRecorder.onstop = () => {
          const blob = new Blob(this.audioChunks, { type: 'audio/webm' });
          if (this.mediaStream) {
            this.mediaStream.getTracks().forEach(t => t.stop());
          }
          if (this.audioContext) {
            try { this.audioContext.close(); } catch (e) {}
          }
          resolve(blob);
        };
        this.mediaRecorder.stop();
      } else {
        resolve(null);
      }
    });
  }
}

// 3. Resilient Client-Side Engine (Guarantees zero 404s on GitHub Pages / Static Hosting)
const clientOrders = {};

function getLocalOrder(id) {
  if (!clientOrders[id]) {
    clientOrders[id] = {
      id: id,
      order_type: 'Parcel',
      address: 'Banjara Hills, Hyderabad',
      status: 'Draft',
      sender_lang: 'en',
      receiver_lang: 'te',
      rider_lang: 'hi',
      sender_details: {
        item: 'not given',
        pickup_spot: 'not given',
        recognition: 'not given',
        other_items: 'not given',
        receiver_name: 'not given',
        receiver_phone: 'not given',
        destination: 'Banjara Hills, Hyderabad'
      },
      receiver_steps: [],
      otp: String(Math.floor(1000 + Math.random() * 9000)),
      rescue_active: false,
      rescue_message: null,
      rider_name: 'Ravi'
    };
  }
  return clientOrders[id];
}

// Intercept fetch for seamless static hosting on GitHub Pages
const originalFetch = window.fetch;
window.fetch = async function(url, options = {}) {
  const urlStr = String(url);
  
  // Try real network request first
  try {
    const response = await originalFetch(url, options);
    if (response.ok || response.status !== 404) {
      return response;
    }
  } catch (err) {
    // Network failed or offline - use client engine below
  }

  // Client-Side Engine for GitHub Pages
  if (urlStr.includes('/api/orders')) {
    const parts = urlStr.split('/api/orders')[1].split('/').filter(Boolean);
    const orderId = parts[0] || ('WAY-' + Math.floor(1000 + Math.random() * 9000));
    const subRoute = parts[1];
    const order = getLocalOrder(orderId);
    let body = {};
    if (options.body && typeof options.body === 'string') {
      try { body = JSON.parse(options.body); } catch (e) {}
    }

    if (options.method === 'POST' && parts.length === 0) {
      // Create order
      const newId = 'WAY-' + Math.floor(1000 + Math.random() * 9000);
      const newOrder = getLocalOrder(newId);
      newOrder.order_type = body.order_type || 'Parcel';
      newOrder.address = body.address || 'Banjara Hills, Hyderabad';
      newOrder.sender_details.destination = newOrder.address;
      if (['Food', 'Groceries', 'Bike-taxi'].includes(newOrder.order_type)) {
        newOrder.status = 'Booked';
        newOrder.sender_details.item = newOrder.order_type + ' order';
        newOrder.sender_details.pickup_spot = 'Store counter';
        newOrder.sender_details.receiver_name = 'Priya';
        newOrder.sender_details.receiver_phone = '9876543210';
        newOrder.receiver_steps = ['Main gate entrance', 'Lift to 2nd floor', 'Flat 204'];
      }
      return new Response(JSON.stringify(newOrder), { status: 200, headers: { 'Content-Type': 'application/json' } });
    }

    if (subRoute === 'parse-sender-speech') {
      const text = body.text || '';
      const low = text.toLowerCase();
      // Fast Client-Side Extraction
      if (/charger|laptop|medicines|documents|keys|box|file|tiffin|parcel/i.test(low)) {
        const m = low.match(/(charger|laptop|medicines|documents|keys|box|file|tiffin|parcel)/i);
        order.sender_details.item = m ? m[0].charAt(0).toUpperCase() + m[0].slice(1) : 'Documents';
      }
      if (/door|shoe|rack|reception|counter|gate|table|darwaz/i.test(low)) {
        order.sender_details.pickup_spot = 'Near the door';
      }
      if (/blue|red|black|yellow|green|cover|bag|pouch|neela|box/i.test(low)) {
        order.sender_details.recognition = 'Blue Cover';
      }
      if (/priya|rahul|amit|sharma|kiran/i.test(low)) {
        const nm = low.match(/(priya|rahul|amit|sharma|kiran)/i);
        order.sender_details.receiver_name = nm ? nm[0].charAt(0).toUpperCase() + nm[0].slice(1) : 'Priya';
      }
      const phoneM = text.match(/\b\d{10}\b/);
      if (phoneM) order.sender_details.receiver_phone = phoneM[0];

      return new Response(JSON.stringify({
        sender_details: order.sender_details,
        next_question: null,
        summary: `${order.sender_details.item} at ${order.sender_details.pickup_spot} for ${order.sender_details.receiver_name}. Ready to confirm!`
      }), { status: 200, headers: { 'Content-Type': 'application/json' } });
    }

    if (subRoute === 'confirm-sender') {
      order.status = 'Waiting for receiver';
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    }

    if (subRoute === 'receiver-directions') {
      const steps = (body.text || 'Behind temple, blue gate, second lane').split(/[,.\n]+/).map(s => s.trim()).filter(Boolean).slice(0, 3);
      order.receiver_steps = steps;
      order.status = 'Booked';
      return new Response(JSON.stringify({ steps, otp: order.otp }), { status: 200 });
    }

    if (subRoute === 'rider-ask') {
      const q = (body.question || '').toLowerCase();
      if (q.includes('manzil') || q.includes('floor') || q.includes('flat')) {
        return new Response(JSON.stringify({ answer: 'Yeh booking mein nahi hai.', from_booking: false, is_missing: true }), { status: 200 });
      }
      const ans = order.receiver_steps.length ? order.receiver_steps.join(', ') : 'Mandir ke peeche, neela gate.';
      return new Response(JSON.stringify({ answer: ans, from_booking: true, is_missing: false }), { status: 200 });
    }

    if (subRoute === 'rescue-trigger') {
      order.rescue_active = true;
      return new Response(JSON.stringify({ ok: true }), { status: 200 });
    }

    if (subRoute === 'rescue-resolve') {
      order.rescue_active = false;
      order.rescue_message = body.message || 'Main gate band hai, back gate se aao, guard ko Flat 204 bolo';
      return new Response(JSON.stringify({ ok: true, instruction_translated: order.rescue_message }), { status: 200 });
    }

    if (subRoute === 'verify-otp') {
      const entered = String(body.otp || '').trim();
      if (entered === String(order.otp).trim()) {
        order.status = 'Delivered';
        return new Response(JSON.stringify({ ok: true, delivered: true }), { status: 200 });
      }
      return new Response(JSON.stringify({ ok: false, delivered: false }), { status: 200 });
    }

    if (subRoute === 'status') {
      order.status = body.status || order.status;
      return new Response(JSON.stringify({ ok: true, status: order.status }), { status: 200 });
    }

    // Default GET order
    return new Response(JSON.stringify(order), { status: 200, headers: { 'Content-Type': 'application/json' } });
  }

  return originalFetch(url, options);
};

// 4. Shared 2-Second State Synchronization
function startOrderSync(orderId, onUpdate) {
  if (!orderId) return;

  const fetchState = async () => {
    try {
      const res = await fetch(`/api/orders/${orderId}`);
      if (res.ok) {
        const order = await res.json();
        onUpdate(order);
      }
    } catch (err) {}
  };

  fetchState();
  return setInterval(fetchState, 2000);
}
