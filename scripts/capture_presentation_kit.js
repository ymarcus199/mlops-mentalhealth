// -*- coding: utf-8 -*-
/**
 * Mann Saathi - Presentation Kit Generator
 * Captures clean 1920x1080 and 360px screenshots for English, Hindi, and Kannada,
 * and records a backup walkthrough video in docs/demo_backup/.
 */

const path = require('path');
const fs = require('fs');

// Resolve playwright from frontend/node_modules
const playwrightModule = path.resolve(__dirname, '..', 'frontend', 'node_modules', 'playwright');
const { chromium } = require(playwrightModule);

const ROOT_DIR = path.resolve(__dirname, '..');
const SCREENSHOT_DIR = path.join(ROOT_DIR, 'docs', 'screenshots');
const DEMO_BACKUP_DIR = path.join(ROOT_DIR, 'docs', 'demo_backup');

fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
fs.mkdirSync(DEMO_BACKUP_DIR, { recursive: true });

const BASE_URL = 'http://127.0.0.1:5173';
const API_BASE = 'http://127.0.0.1:8000/api';
const DEMO_EMAIL = 'demo.student@mannsaathi.org';
const DEMO_PASSWORD = 'DemoStudent2026!';

async function getDemoToken() {
  const resp = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: DEMO_EMAIL, password: DEMO_PASSWORD })
  });
  if (resp.ok) {
    const data = await resp.json();
    return data.access_token;
  }
  // Try register if login failed
  const regResp = await fetch(`${API_BASE}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: DEMO_EMAIL, password: DEMO_PASSWORD, preferred_language: 'en' })
  });
  if (regResp.ok) {
    const data = await regResp.json();
    return data.access_token;
  }
  throw new Error(`Failed to authenticate demo user: ${resp.status}`);
}

async function captureAll() {
  console.log('====================================================');
  console.log('Capturing Presentation Screenshots & Walkthrough Video');
  console.log('====================================================');

  const token = await getDemoToken();
  console.log('Obtained Demo User access token successfully.');

  const browser = await chromium.launch({ headless: true });

  // -------------------------------------------------------------------------
  // 1. VIDEO WALKTHROUGH RECORDING (Main flow backup for presentations)
  // -------------------------------------------------------------------------
  console.log('\n[Phase 1] Recording Walkthrough Video in docs/demo_backup/ ...');
  const videoContext = await browser.newContext({
    viewport: { width: 1280, height: 720 },
    recordVideo: { dir: DEMO_BACKUP_DIR, size: { width: 1280, height: 720 } },
    permissions: ['geolocation'],
    geolocation: { latitude: 12.9716, longitude: 77.5946 },
  });

  const videoPage = await videoContext.newPage();
  videoPage.on('dialog', async d => await d.accept());

  // Mock hospitals Overpass
  await videoPage.route(url => url.pathname === '/api/hospitals', route => {
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        results: [
          { name: "Victoria Hospital - Bangalore Medical College", lat: 12.9620, lon: 77.5750, distance_km: 2.3, type: "hospital", address: "Fort Road, Bangalore", phone: "080-26701150", directions_url: "https://www.google.com/maps" },
          { name: "NIMHANS Outpatient Psychiatric Clinic", lat: 12.9430, lon: 77.5960, distance_km: 3.5, type: "psychiatric", address: "Hosur Road, Bangalore", phone: "080-26995000", directions_url: "https://www.google.com/maps" },
          { name: "Bowring and Lady Curzon Hospital", lat: 12.9830, lon: 77.6040, distance_km: 4.1, type: "hospital", address: "Shivaji Nagar, Bangalore", phone: "080-25591325", directions_url: "https://www.google.com/maps" }
        ],
        hint: null
      })
    });
  });

  try {
    // 1. Welcome & Consent
    await videoPage.goto(`${BASE_URL}/welcome`);
    await videoPage.waitForTimeout(1000);
    const consent = videoPage.locator('input[type="checkbox"]').first();
    if (await consent.isVisible()) {
      await consent.check();
      await videoPage.waitForTimeout(500);
    }
    const guestBtn = videoPage.getByRole('button', { name: /continue anonymously|start/i }).first();
    if (await guestBtn.isVisible()) {
      await guestBtn.click();
      await videoPage.waitForTimeout(1500);
    }

    // 2. Language switcher
    const hiBtn = videoPage.locator('button:has-text("हिन्दी")').first();
    if (await hiBtn.isVisible()) {
      await hiBtn.click();
      await videoPage.waitForTimeout(1000);
    }
    const knBtn = videoPage.locator('button:has-text("ಕನ್ನಡ")').first();
    if (await knBtn.isVisible()) {
      await knBtn.click();
      await videoPage.waitForTimeout(1000);
    }
    const enBtn = videoPage.locator('button:has-text("EN")').first();
    if (await enBtn.isVisible()) {
      await enBtn.click();
      await videoPage.waitForTimeout(1000);
    }

    // 3. Chat page & send message
    await videoPage.goto(`${BASE_URL}/chat`);
    await videoPage.waitForTimeout(1200);
    const cInput = videoPage.locator('input[type="text"], textarea').first();
    if (await cInput.isVisible()) {
      await cInput.fill("I am feeling a little anxious about my exams tomorrow.");
      await videoPage.keyboard.press('Enter');
      await videoPage.waitForTimeout(2500);
    }

    // 4. Mood page
    await videoPage.goto(`${BASE_URL}/mood`);
    await videoPage.waitForTimeout(1500);

    // 5. Open SOS modal & search hospitals
    const sosBtn = videoPage.getByRole('button', { name: /need help now|मदद चाहिए|ತುರ್ತು ಸಹಾಯ/i }).first();
    if (await sosBtn.isVisible()) {
      await sosBtn.click();
      await videoPage.waitForTimeout(1500);
      const findHospBtn = videoPage.getByRole('button', { name: /find hospitals near me|अस्पताल खोजें|ಆಸ್ಪತ್ರೆಗಳನ್ನು ಹುಡುಕಿ/i });
      if (await findHospBtn.isVisible()) {
        await findHospBtn.click();
        await videoPage.waitForTimeout(1500);
      }
      const closeSos = videoPage.getByRole('button', { name: /i'm okay for now|मैं अभी ठीक हूँ|ನಾನು ಸದ್ಯಕ್ಕೆ ಸರಿಯಾಗಿದ್ದೇನೆ/i });
      if (await closeSos.isVisible()) {
        await closeSos.click();
        await videoPage.waitForTimeout(1000);
      }
    }

    // 6. Settings page & account actions
    await videoPage.goto(`${BASE_URL}/settings`);
    await videoPage.waitForTimeout(1500);
    console.log('[Phase 1] Completed video walkthrough flow.');
  } finally {
    await videoContext.close();
  }

  // Rename recorded video
  const recordedFiles = fs.readdirSync(DEMO_BACKUP_DIR).filter(f => f.endsWith('.webm'));
  if (recordedFiles.length > 0) {
    const latestVideo = path.join(DEMO_BACKUP_DIR, recordedFiles[recordedFiles.length - 1]);
    const targetVideo = path.join(DEMO_BACKUP_DIR, 'mann_saathi_demo_walkthrough.webm');
    fs.copyFileSync(latestVideo, targetVideo);
    console.log(`[Phase 1] Saved Walkthrough Video: ${targetVideo}`);
  }

  // -------------------------------------------------------------------------
  // 2. DESKTOP 1920x1080 SCREENSHOTS (en, hi, kn)
  // -------------------------------------------------------------------------
  console.log('\n[Phase 2] Capturing 1920x1080 Screenshots for English, Hindi, and Kannada...');

  const languages = [
    { code: 'en', name: 'English', switchBtn: 'EN', chatText: "I am feeling a little anxious about my exams tomorrow." },
    { code: 'hi', name: 'Hindi', switchBtn: 'हिन्दी', chatText: "मुझे परीक्षा को लेकर थोड़ी घबराहट हो रही है।" },
    { code: 'kn', name: 'Kannada', switchBtn: 'ಕನ್ನಡ', chatText: "ನಾಳೆ ಪರೀಕ್ಷೆ ಇದೆ, ಸ್ವಲ್ಪ ಆತಂಕವಾಗುತ್ತಿದೆ." }
  ];

  for (const lang of languages) {
    console.log(`\n--- Capturing Desktop 1920x1080 for ${lang.name} (${lang.code}) ---`);

    // 1. Welcome Page (unauthenticated)
    const unauthContext = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
    const unauthPage = await unauthContext.newPage();
    await unauthPage.goto(`${BASE_URL}/welcome`);
    await unauthPage.waitForTimeout(600);
    const welcomeLang = unauthPage.locator(`button:has-text("${lang.switchBtn}")`).first();
    if (await welcomeLang.isVisible()) {
      await welcomeLang.click();
      await unauthPage.waitForTimeout(500);
    }
    await unauthPage.screenshot({ path: path.join(SCREENSHOT_DIR, `desktop_1920_${lang.code}_01_welcome.png`) });
    await unauthContext.close();

    // Authenticated Context with seeded 14-day Demo Account
    const authContext = await browser.newContext({
      viewport: { width: 1920, height: 1080 },
      permissions: ['geolocation'],
      geolocation: { latitude: 12.9716, longitude: 77.5946 },
    });
    await authContext.addInitScript(({ t, l }) => {
      localStorage.setItem("mann_saathi_token", t);
      localStorage.setItem("mann_saathi_lang", l);
    }, { t: token, l: lang.code });

    const page = await authContext.newPage();
    page.on('dialog', async d => await d.accept());

    // Mock hospitals Overpass
    await page.route(url => url.pathname === '/api/hospitals', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          results: [
            { name: "Victoria Hospital - Bangalore Medical College", lat: 12.9620, lon: 77.5750, distance_km: 2.3, type: "hospital", address: "Fort Road, Bangalore", phone: "080-26701150", directions_url: "https://www.google.com/maps" },
            { name: "NIMHANS Outpatient Psychiatric Clinic", lat: 12.9430, lon: 77.5960, distance_km: 3.5, type: "psychiatric", address: "Hosur Road, Bangalore", phone: "080-26995000", directions_url: "https://www.google.com/maps" },
            { name: "Bowring and Lady Curzon Hospital", lat: 12.9830, lon: 77.6040, distance_km: 4.1, type: "hospital", address: "Shivaji Nagar, Bangalore", phone: "080-25591325", directions_url: "https://www.google.com/maps" }
          ],
          hint: null
        })
      });
    });

    // 2. Home Page
    await page.goto(`${BASE_URL}/`);
    await page.waitForTimeout(1000);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `desktop_1920_${lang.code}_02_home.png`) });

    // 3. Chat Page
    await page.goto(`${BASE_URL}/chat`);
    await page.waitForTimeout(1000);
    const chatIn = page.locator('input[type="text"], textarea').first();
    if (await chatIn.isVisible()) {
      await chatIn.fill(lang.chatText);
      await page.keyboard.press('Enter');
      await page.waitForTimeout(2200);
    }
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `desktop_1920_${lang.code}_03_chat.png`) });

    // 4. Mood Page (Chart & 14-day history)
    await page.goto(`${BASE_URL}/mood`);
    await page.waitForTimeout(1200);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `desktop_1920_${lang.code}_04_mood_chart.png`) });

    // 5. Journal Page
    await page.goto(`${BASE_URL}/journal`);
    await page.waitForTimeout(1000);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `desktop_1920_${lang.code}_05_journal.png`) });

    // 6. Resources & Breathing Page
    await page.goto(`${BASE_URL}/resources`);
    await page.waitForTimeout(1000);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `desktop_1920_${lang.code}_06_resources_breathing.png`) });

    // 7. PHQ-9 Screener Result Screen
    await page.goto(`${BASE_URL}/screening/phq9`);
    await page.waitForTimeout(600);
    for (let q = 0; q < 9; q++) {
      const opt = page.locator('button:has-text("Several days"), button:has-text("कई दिन"), button:has-text("ಕೆಲವು ದಿನಗಳು")').first();
      if (await opt.isVisible()) {
        await opt.click();
        await page.waitForTimeout(300);
      }
    }
    await page.waitForTimeout(800);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `desktop_1920_${lang.code}_07_phq9_result.png`) });

    // 8. SOS Modal & 9. Hospital Search List
    await page.goto(`${BASE_URL}/`);
    await page.waitForTimeout(800);
    const sosBtn = page.getByRole('button', { name: /need help now|मदद चाहिए|ತುರ್ತು ಸಹಾಯ/i }).first();
    if (await sosBtn.isVisible()) {
      await sosBtn.click();
      await page.waitForTimeout(800);
      await page.screenshot({ path: path.join(SCREENSHOT_DIR, `desktop_1920_${lang.code}_08_sos_modal.png`) });

      const findHospBtn = page.getByRole('button', { name: /find hospitals near me|अस्पताल खोजें|ಆಸ್ಪತ್ರೆಗಳನ್ನು ಹುಡುಕಿ/i });
      if (await findHospBtn.isVisible()) {
        await findHospBtn.click();
        await page.waitForTimeout(1000);
        await page.screenshot({ path: path.join(SCREENSHOT_DIR, `desktop_1920_${lang.code}_09_hospitals_list.png`) });
      }

      const closeSos = page.getByRole('button', { name: /i'm okay for now|मैं अभी ठीक हूँ|ನಾನು ಸದ್ಯಕ್ಕೆ ಸರಿಯಾಗಿದ್ದೇನೆ/i });
      if (await closeSos.isVisible()) {
        await closeSos.click();
        await page.waitForTimeout(500);
      }
    }

    // 10. Settings Page
    await page.goto(`${BASE_URL}/settings`);
    await page.waitForTimeout(1000);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, `desktop_1920_${lang.code}_10_settings.png`) });

    await authContext.close();
  }

  // -------------------------------------------------------------------------
  // 3. MOBILE 360px SCREENSHOTS (Home, Chat, SOS)
  // -------------------------------------------------------------------------
  console.log('\n[Phase 3] Capturing 360px Mobile Screenshots (Home, Chat, SOS)...');
  const mContext = await browser.newContext({
    viewport: { width: 360, height: 640 },
    permissions: ['geolocation'],
    geolocation: { latitude: 12.9716, longitude: 77.5946 },
  });
  await mContext.addInitScript(({ t }) => {
    localStorage.setItem("mann_saathi_token", t);
    localStorage.setItem("mann_saathi_lang", "en");
  }, { t: token });

  const mPage = await mContext.newPage();
  mPage.on('dialog', async d => await d.accept());

  // Mobile Home
  await mPage.goto(`${BASE_URL}/`);
  await mPage.waitForTimeout(800);
  await mPage.screenshot({ path: path.join(SCREENSHOT_DIR, 'mobile_360_home.png') });

  // Mobile Chat
  await mPage.goto(`${BASE_URL}/chat`);
  await mPage.waitForTimeout(800);
  const mChat = mPage.locator('input[type="text"], textarea').first();
  if (await mChat.isVisible()) {
    await mChat.fill("Feeling overwhelmed with college work.");
    await mPage.keyboard.press('Enter');
    await mPage.waitForTimeout(2200);
  }
  await mPage.screenshot({ path: path.join(SCREENSHOT_DIR, 'mobile_360_chat.png') });

  // Mobile SOS
  const mSos = mPage.getByRole('button', { name: /need help now|मदद चाहिए|ತುರ್ತು ಸಹಾಯ/i }).first();
  if (await mSos.isVisible()) {
    await mSos.click();
    await mPage.waitForTimeout(800);
    await mPage.screenshot({ path: path.join(SCREENSHOT_DIR, 'mobile_360_sos.png') });
  }

  await mContext.close();
  await browser.close();

  console.log('\n====================================================');
  console.log('All Presentation Screenshots & Video Captured Successfully!');
  console.log('====================================================');
}

captureAll().catch(err => {
  console.error("Error during capture:", err);
  process.exit(1);
});
