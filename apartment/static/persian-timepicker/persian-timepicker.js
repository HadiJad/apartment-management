/*!
 * Persian Time Picker — ساعت‌گزین فارسی (الهام‌گرفته از HandyControl DateTimePicker)
 * ------------------------------------------------------------
 * - هدر رنگی با نمایش دیجیتال ۲۴ ساعته (ساعت / دقیقه قابل کلیک)
 * - حلقه بیرونی: دقیقه‌ها ۰۰ تا ۵۹ | حلقه میانی: ساعت‌ها ۰۰ تا ۲۳
 * - کاملاً هماهنگ با تم تاریک/روشن پروژه (متغیرهای CSS)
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
    this.onConfirm = typeof options.onConfirm === 'function' ? options.onConfirm : null;
    this._applyInitial(options.initial || '08:30');
    this.mode = options.mode === 'm' ? 'm' : 'h'; // 'h' = ساعت | 'm' = دقیقه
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
    box.setAttribute('role', 'dialog');
    box.setAttribute('aria-label', 'انتخاب ساعت');
    box.tabIndex = -1;

    /* — هدر: نمایش دیجیتال ۲۴ ساعته به سبک HandyControl — */
    var header = document.createElement('div');
    header.className = 'ptp__header';

    var digital = document.createElement('div');
    digital.className = 'ptp__digital';
    digital.setAttribute('dir', 'ltr');

    var segH = document.createElement('button');
    segH.type = 'button';
    segH.className = 'ptp__seg ptp__seg--h';
    segH.setAttribute('title', 'انتخاب ساعت');
    segH.setAttribute('aria-label', 'انتخاب ساعت');
    segH.setAttribute('aria-pressed', 'false');

    var colon = document.createElement('span');
    colon.className = 'ptp__colon';
    colon.setAttribute('aria-hidden', 'true');
    colon.textContent = ':';

    var segM = document.createElement('button');
    segM.type = 'button';
    segM.className = 'ptp__seg ptp__seg--m';
    segM.setAttribute('title', 'انتخاب دقیقه');
    segM.setAttribute('aria-label', 'انتخاب دقیقه');
    segM.setAttribute('aria-pressed', 'false');

    digital.appendChild(segH);
    digital.appendChild(colon);
    digital.appendChild(segM);

    var modeLabel = document.createElement('span');
    modeLabel.className = 'ptp__mode-label';

    header.appendChild(digital);
    header.appendChild(modeLabel);

    /* — بدنه: صفحه ساعت (دو حلقه هم‌مرکز) — */
    var body = document.createElement('div');
    body.className = 'ptp__body';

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
    body.appendChild(dial);

    /* — فوتر: میان‌بر «اکنون» و تأیید — */
    var footer = document.createElement('div');
    footer.className = 'ptp__footer';

    var nowBtn = document.createElement('button');
    nowBtn.type = 'button';
    nowBtn.className = 'ptp__btn ptp__btn--ghost';
    nowBtn.textContent = 'اکنون';

    var okBtn = document.createElement('button');
    okBtn.type = 'button';
    okBtn.className = 'ptp__btn ptp__btn--primary';
    okBtn.textContent = 'تأیید';

    footer.appendChild(nowBtn);
    footer.appendChild(okBtn);

    box.appendChild(header);
    box.appendChild(body);
    box.appendChild(footer);
    this.root.appendChild(box);

    this.el = {
      box: box,
      header: header,
      face: face,
      segH: segH,
      segM: segM,
      modeLabel: modeLabel,
      nowBtn: nowBtn,
      okBtn: okBtn
    };

    /* — رویدادها — */
    segH.addEventListener('click', function () {
      self.mode = 'h';
      self._update(true);
    });
    segM.addEventListener('click', function () {
      self.mode = 'm';
      self._update(true);
    });

    nowBtn.addEventListener('click', function () {
      var now = new Date();
      self.h24 = now.getHours();
      self.minute = now.getMinutes();
      self._update();
    });

    okBtn.addEventListener('click', function () {
      if (self.onConfirm) self.onConfirm(self.value, self);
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

    /* Enter = تأیید (زمانی که خود پیکر فوکوس دارد) | Escape توسط attach مدیریت می‌شود */
    box.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && e.target === box) {
        if (self.onConfirm) self.onConfirm(self.value, self);
      }
    });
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
      this._update(true);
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

    /* نمایش دیجیتال و برجسته‌سازی بخش فعال */
    this.el.segH.textContent = toFa(this.h24, 2);
    this.el.segM.textContent = toFa(this.minute, 2);
    this.el.segH.classList.toggle('is-active', isHour);
    this.el.segM.classList.toggle('is-active', !isHour);
    this.el.segH.setAttribute('aria-pressed', isHour ? 'true' : 'false');
    this.el.segM.setAttribute('aria-pressed', isHour ? 'false' : 'true');
    this.el.modeLabel.textContent = isHour ? 'ساعت' : 'دقیقه';
    this.el.box.classList.toggle('is-mode-h', isHour);
    this.el.box.classList.toggle('is-mode-m', !isHour);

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
    function onViewportChange() {
      position();
    }
    function close() {
      if (!pop) return;
      /* بازگرداندن فوکوس به اینپوت بدون باز شدن دوباره */
      if (pop.contains(document.activeElement)) {
        try { input.focus({ preventScroll: true }); } catch (err) { input.focus(); }
      }
      window.removeEventListener('resize', onViewportChange);
      window.removeEventListener('scroll', onViewportChange, true);
      pop.remove();
      pop = null;
      picker = null;
      document.removeEventListener('pointerdown', onDocDown, true);
      document.removeEventListener('keydown', onKey, true);
    }

    function position() {
      if (!pop) return;
      var r = input.getBoundingClientRect();
      var pw = pop.offsetWidth;
      var ph = pop.offsetHeight;
      var vw = document.documentElement.clientWidth;
      var vh = document.documentElement.clientHeight;
      var viewL = window.scrollX;
      var viewT = window.scrollY;

      /* تراز لبه راست اینپوت (RTL) با محدودسازی داخل ویوپورت */
      var left = r.right + viewL - pw;
      left = Math.max(8 + viewL, Math.min(left, viewL + vw - pw - 8));

      /* اگر پایین فضای کافی نبود، پاپ‌آپ را بالای اینپوت باز کن */
      var top = r.bottom + viewT + 8;
      if (r.bottom + ph + 12 > vh && r.top - ph - 8 > 0) {
        top = r.top + viewT - ph - 8;
      }
      top = Math.max(8 + viewT, top);

      pop.style.left = left + 'px';
      pop.style.top = top + 'px';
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
        },
        onConfirm: function (v, p) {
          input.value = v;
          try { input.dispatchEvent(new Event('change', { bubbles: true })); } catch (err) { /* ignore */ }
          if (options.onConfirm) options.onConfirm(v, p);
          close();
        }
      });
      position();
      window.addEventListener('resize', onViewportChange);
      window.addEventListener('scroll', onViewportChange, true);

      /* فوکوس داخل پیکر برای پشتیبانی از صفحه‌کلید (Enter = تأیید) */
      try { picker.el.box.focus({ preventScroll: true }); } catch (err) { picker.el.box.focus(); }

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
    /* در حالت زبان انگلیسی از input type=time استفاده می‌شود */
    if (document.documentElement.getAttribute('data-active-language') !== 'fa') {
      return;
    }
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
