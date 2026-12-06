/*!
 * Persian Time Picker — ساعت‌گزین فارسی (طراحی مکانیکی/ساعتی — ۲۴ ساعته)
 * ------------------------------------------------------------
 * - حلقه بیرونی: دقیقه‌ها ۰۰ تا ۵۹ | حلقه میانی: ساعت‌ها ۰۰ تا ۲۳ (نمایش ۲۴ ساعته)
 * - بدون ق.ظ/ب.ظ — نمایش دیجیتال با ارقام فارسی (فونت پیشنهادی: Vazirmatn)
 * - بدون هیچ وابستگی (Vanilla JS) — مقدار خروجی: "HH:MM" به‌صورت ۲۴ ساعته
 *   (سازگار با TimeField جنگو)
 *
 * استفاده:
 *   رندر داخل یک ظرف:  new PersianTimePicker('#container', { initial: '08:30', onChange: fn })
 *   اتصال به اینپوت:   PersianTimePicker.attach('#id_input', { initial: '21:15' })
 *   اتصال خودکار:      <input class="js-persian-time" readonly>
 */
(function (global) {
  'use strict';

  var FA_DIGITS = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];

  /* تبدیل ارقام انگلیسی به فارسی (با امکان صفر پیشوند) */
  function toFa(input, pad) {
    var s = String(input);
    if (pad) s = s.length < pad ? ('00' + s).slice(-pad) : s;
    var out = '';
    for (var i = 0; i < s.length; i++) {
      var c = s.charCodeAt(i);
      out += (c >= 48 && c <= 57) ? FA_DIGITS[c - 48] : s.charAt(i);
    }
    return out;
  }

  /* تبدیل ارقام فارسی/عربی به انگلیسی (برای پارس مقدار اولیه) */
  function faToEn(str) {
    var out = '';
    for (var i = 0; i < str.length; i++) {
      var c = str.charCodeAt(i);
      if (c >= 0x06F0 && c <= 0x06F9) out += String(c - 0x06F0);
      else if (c >= 0x0660 && c <= 0x0669) out += String(c - 0x0660);
      else out += str.charAt(i);
    }
    return out;
  }

  /* شعاع حلقه‌ها نسبت به قطر صفحه + مرزها */
  var REL_MIN = 0.435;   // حلقه دقیقه (بیرونی)
  var REL_HR = 0.33;     // حلقه ۲۴ ساعته (میانی) — ۰۰ در بالا، ۱۲ در پایین
  var REL_BOUND = 0.38;  // مرز بین دو حلقه
  var REL_DEAD = 0.13;   // ناحیه مرکز = تغییر حالت ساعت/دقیقه

  function PersianTimePicker(root, options) {
    options = options || {};
    this.root = typeof root === 'string' ? document.querySelector(root) : root;
    if (!this.root) throw new Error('PersianTimePicker: container not found');
    this.onChange = typeof options.onChange === 'function' ? options.onChange : null;
    this._applyInitial(options.initial || '08:30');
    this.mode = 'h'; // 'h' = ساعت | 'm' = دقیقه
    this._build();
    this._update(true);
  }

  PersianTimePicker.prototype._applyInitial = function (value) {
    var m = faToEn(String(value)).match(/(\d{1,2})\s*[:.]\s*(\d{1,2})/);
    var h = m ? parseInt(m[1], 10) : 8;
    var min = m ? parseInt(m[2], 10) : 30;
    if (isNaN(h)) h = 0;
    if (isNaN(min)) min = 0;
    this.h24 = Math.min(23, Math.max(0, h));
    this.minute = Math.min(59, Math.max(0, min));
  };

  /* مقدار استاندارد ۲۴ ساعته "HH:MM" — مناسب ذخیره در دیتابیس */
  Object.defineProperty(PersianTimePicker.prototype, 'value', {
    get: function () {
      return ('0' + this.h24).slice(-2) + ':' + ('0' + this.minute).slice(-2);
    }
  });

  PersianTimePicker.prototype.display = function () {
    return toFa(this.h24, 2) + ':' + toFa(this.minute, 2);
  };

  PersianTimePicker.prototype._build = function () {
    var self = this;
    var box = document.createElement('div');
    box.className = 'ptp';
    box.setAttribute('dir', 'rtl');

    /* — نوار بالا: نمایش دیجیتال ۲۴ ساعته — */
    var top = document.createElement('div');
    top.className = 'ptp__top';
    top.innerHTML =
      '<button type="button" class="ptp__digital" aria-live="polite" title="تغییر حالت ساعت/دقیقه"></button>';

    /* — صفحه ساعت (دو حلقه هم‌مرکز) — */
    var dial = document.createElement('div');
    dial.className = 'ptp__dial';
    var face = document.createElement('div');
    face.className = 'ptp__face';

    var i, el;
    /* حلقه دقیقه: ۶۰ عدد */
    for (i = 0; i < 60; i++) {
      el = document.createElement('div');
      el.className = 'ptp__item ptp__item--min' + (i % 5 === 0 ? ' ptp__item--min5' : '');
      el.textContent = toFa(i, 2);
      el.setAttribute('data-min', i);
      this._place(el, i * 6, REL_MIN);
      face.appendChild(el);
    }
    /* حلقه ساعت ۲۴ ساعته: ۲۴ عدد (۰۰ در بالا، ۰۶ راست، ۱۲ پایین، ۱۸ چپ) */
    for (i = 0; i < 24; i++) {
      el = document.createElement('div');
      el.className = 'ptp__item ptp__item--hr';
      el.textContent = toFa(i, 2);
      el.setAttribute('data-hr', i);
      this._place(el, i * 15, REL_HR);
      face.appendChild(el);
    }

    /* عقربه، گوی نوک عقربه و پین مرکزی */
    this.elHand = document.createElement('div');
    this.elHand.className = 'ptp__hand';
    this.elKnob = document.createElement('div');
    this.elKnob.className = 'ptp__knob';
    this.elCenter = document.createElement('div');
    this.elCenter.className = 'ptp__center';
    face.appendChild(this.elHand);
    face.appendChild(this.elKnob);
    face.appendChild(this.elCenter);

    dial.appendChild(face);
    box.appendChild(top);
    box.appendChild(dial);
    this.root.appendChild(box);

    this.el = {
      box: box,
      face: face,
      digital: top.querySelector('.ptp__digital')
    };

    /* — رویدادها — */
    /* کلیک روی ساعت دیجیتال = تغییر حالت ساعت/دقیقه */
    this.el.digital.addEventListener('click', function () {
      self.mode = self.mode === 'h' ? 'm' : 'h';
      self._update();
    });

    /* کلیک/کشیدن روی صفحه */
    var dragging = false;
    face.addEventListener('pointerdown', function (e) {
      dragging = true;
      if (face.setPointerCapture && e.pointerId != null) {
        try { face.setPointerCapture(e.pointerId); } catch (err) { /* ignore */ }
      }
      self._pick(e, true);
      e.preventDefault();
    });
    face.addEventListener('pointermove', function (e) {
      if (dragging) self._pick(e, false);
    });
    function stop() { dragging = false; }
    face.addEventListener('pointerup', stop);
    face.addEventListener('pointercancel', stop);
  };

  /* قرار دادن یک عدد روی صفحه با زاویه و شعاع نسبی */
  PersianTimePicker.prototype._place = function (el, angleDeg, rel) {
    var a = angleDeg * Math.PI / 180;
    el.style.left = (50 + rel * 100 * Math.sin(a)) + '%';
    el.style.top = (50 - rel * 100 * Math.cos(a)) + '%';
  };

  /* انتخاب بر اساس مختصات اشاره‌گر: حلقه میانی = ساعت، بیرونی = دقیقه */
  PersianTimePicker.prototype._pick = function (e, isDown) {
    var rect = this.el.face.getBoundingClientRect();
    if (!rect.width) return;
    var dx = e.clientX - (rect.left + rect.width / 2);
    var dy = e.clientY - (rect.top + rect.height / 2);
    var dist = Math.sqrt(dx * dx + dy * dy);
    var size = rect.width; /* شعاع حلقه‌ها کسری از قطر صفحه‌اند (همان units در _place) */

    if (dist < size * REL_DEAD) {
      /* ناحیه مرکز: فقط در کلیک اول حالت را عوض کن */
      if (isDown) this.mode = this.mode === 'h' ? 'm' : 'h';
      return;
    }

    var ang = Math.atan2(dx, -dy) * 180 / Math.PI;
    if (ang < 0) ang += 360;

    if (dist <= size * REL_BOUND) {
      /* حلقه میانی: ساعت ۲۴ ساعته */
      this.h24 = Math.round(ang / 15) % 24;
      this.mode = 'h';
    } else {
      /* حلقه بیرونی: دقیقه */
      this.minute = Math.round(ang / 6) % 60;
      this.mode = 'm';
    }
    this._update();
  };

  /* هم‌زمان‌سازی ظاهر (عقربه، گوی، اعداد فعال، نمایش دیجیتال) */
  PersianTimePicker.prototype._update = function (silent) {
    var isHour = this.mode === 'h';
    var ang = isHour ? this.h24 * 15 : this.minute * 6;
    var rel = isHour ? REL_HR : REL_MIN;

    this.elHand.style.height = (rel * 100) + '%';
    this.elHand.style.transform = 'rotate(' + ang + 'deg)';

    var a = ang * Math.PI / 180;
    this.elKnob.style.left = (50 + rel * 100 * Math.sin(a)) + '%';
    this.elKnob.style.top = (50 - rel * 100 * Math.cos(a)) + '%';

    this.el.digital.textContent = this.display();

    var old = this.el.face.querySelectorAll('.ptp__item.is-selected');
    for (var i = 0; i < old.length; i++) old[i].classList.remove('is-selected');
    var mEl = this.el.face.querySelector('[data-min="' + this.minute + '"]');
    var hEl = this.el.face.querySelector('[data-hr="' + this.h24 + '"]');
    if (mEl) mEl.classList.add('is-selected');
    if (hEl) hEl.classList.add('is-selected');

    if (!silent && this.onChange) this.onChange(this.value, this);
  };

  /* ============================================================
     حالت اتصال به اینپوت: کلیک/فوکوس روی input → پاپ‌آپ پیکر
     مقدار انتخابی با فرمت "HH:MM" داخل input نوشته می‌شود
     و رویداد change استاندارد هم dispatch می‌شود (سازگار با جنگو).
     ============================================================ */
  PersianTimePicker.attach = function (input, options) {
    input = typeof input === 'string' ? document.querySelector(input) : input;
    if (!input) throw new Error('PersianTimePicker.attach: input not found');
    options = options || {};

    var pop = null;
    var picker = null;

    function onDocDown(e) {
      if (pop && !pop.contains(e.target) && e.target !== input) close();
    }
    function onKey(e) {
      if (e.key === 'Escape') close();
    }
    function close() {
      if (!pop) return;
      pop.remove();
      pop = null;
      picker = null;
      document.removeEventListener('pointerdown', onDocDown, true);
      document.removeEventListener('keydown', onKey, true);
    }

    function open() {
      if (pop) return;
      pop = document.createElement('div');
      pop.className = 'ptp-pop';
      document.body.appendChild(pop);
      picker = new PersianTimePicker(pop, {
        initial: input.value || options.initial || '08:30',
        onChange: function (v, p) {
          input.value = v;
          try { input.dispatchEvent(new Event('change', { bubbles: true })); } catch (err) { /* ignore */ }
          if (options.onChange) options.onChange(v, p);
        }
      });
      /* جای‌گذاری پاپ‌آپ: تراز لبه راست اینپوت (RTL) */
      var r = input.getBoundingClientRect();
      var pw = pop.offsetWidth;
      var left = r.right + window.scrollX - pw;
      left = Math.max(8 + window.scrollX,
        Math.min(left, window.scrollX + document.documentElement.clientWidth - pw - 8));
      pop.style.left = left + 'px';
      pop.style.top = (r.bottom + window.scrollY + 8) + 'px';

      setTimeout(function () {
        document.addEventListener('pointerdown', onDocDown, true);
        document.addEventListener('keydown', onKey, true);
      }, 0);
      if (typeof options.onOpen === 'function') options.onOpen(picker);
    }

    input.addEventListener('click', open);
    input.addEventListener('focus', function () { if (!pop) open(); });
    input.setAttribute('autocomplete', 'off');

    return {
      open: open,
      close: close,
      get picker() { return picker; }
    };
  };

  /* اتصال خودکار به همه اینپوت‌های کلاس js-persian-time (مثلاً ویجت جنگو) */
  function autoInit() {
    var inputs = document.querySelectorAll('input.js-persian-time');
    for (var i = 0; i < inputs.length; i++) {
      if (!inputs[i]._ptpBound) {
        PersianTimePicker.attach(inputs[i]);
        inputs[i]._ptpBound = true;
      }
    }
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', autoInit);
  } else {
    autoInit();
  }

  global.PersianTimePicker = PersianTimePicker;

})(typeof window !== 'undefined' ? window : this);
