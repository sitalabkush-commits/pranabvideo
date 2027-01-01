(function () {
  "use strict";
  var CFG = window.APP_CONFIG || {};
  var COGNITO = "https://cognito-idp." + CFG.REGION + ".amazonaws.com/";
  var $ = function (id) { return document.getElementById(id); };
  var reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var MAX_CHARS = 2, MAX_BYTES = 8 * 1024 * 1024, TYPES = ["image/jpeg", "image/png", "image/webp"];
  var tokens = JSON.parse(localStorage.getItem("pv_tokens") || "null");
  var pendingChallenge = null;
  var poller = null;

  // ---------------- Splash ----------------
  function runSplash(done) {
    var name = $("splash-name"), text = "Pranab Video";
    if (reduced) {
      name.textContent = text;
      setTimeout(function () { $("splash").classList.add("out"); setTimeout(done, 400); }, 900);
      return;
    }
    var box = $("particles");
    for (var i = 0; i < 26; i++) {
      var p = document.createElement("i");
      p.style.top = Math.round(Math.random() * 100) + "%";
      p.style.animationDuration = (1.6 + Math.random() * 1.8) + "s";
      p.style.animationDelay = (Math.random() * 2.2) + "s";
      var sz = 3 + Math.random() * 6; p.style.width = p.style.height = sz + "px";
      box.appendChild(p);
    }
    for (var j = 0; j < text.length; j++) {
      var sp = document.createElement("span");
      sp.textContent = text[j] === " " ? "\u00a0" : text[j];
      if (text[j] === " ") sp.className = "sp";
      sp.style.setProperty("--i", j);
      sp.style.animationDelay = (1.9 + j * 0.09) + "s";
      name.appendChild(sp);
    }
    setTimeout(function () { name.classList.add("shine"); }, 3100);
    setTimeout(function () { $("splash").classList.add("out"); }, 4700);
    setTimeout(done, 5300);
  }

  // ---------------- Cognito (direct from browser) ----------------
  function cognito(target, body) {
    return fetch(COGNITO, {
      method: "POST",
      headers: { "X-Amz-Target": "AWSCognitoIdentityProviderService." + target, "Content-Type": "application/x-amz-json-1.1" },
      body: JSON.stringify(body)
    }).then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error(j.message || "Sign in failed"); return j; }); });
  }
  function saveTokens(r, keepRefresh) {
    tokens = { id: r.IdToken, refresh: r.RefreshToken || keepRefresh, exp: Date.now() + (r.ExpiresIn - 60) * 1000 };
    localStorage.setItem("pv_tokens", JSON.stringify(tokens));
  }
  function signIn() {
    $("l-err").textContent = ""; $("l-btn").disabled = true;
    var email = $("l-email").value.trim(), pass = $("l-pass").value;
    var p;
    if (pendingChallenge) {
      p = cognito("RespondToAuthChallenge", { ClientId: CFG.CLIENT_ID, ChallengeName: "NEW_PASSWORD_REQUIRED", Session: pendingChallenge,
        ChallengeResponses: { USERNAME: email, NEW_PASSWORD: $("l-new").value } });
    } else {
      p = cognito("InitiateAuth", { AuthFlow: "USER_PASSWORD_AUTH", ClientId: CFG.CLIENT_ID, AuthParameters: { USERNAME: email, PASSWORD: pass } });
    }
    p.then(function (r) {
      if (r.ChallengeName === "NEW_PASSWORD_REQUIRED") {
        pendingChallenge = r.Session; $("l-new-wrap").classList.remove("hidden");
        $("l-err").textContent = "Please choose a new password."; return;
      }
      pendingChallenge = null; saveTokens(r.AuthenticationResult); startApp();
    }).catch(function (e) { $("l-err").textContent = e.message; }).then(function () { $("l-btn").disabled = false; });
  }
  function freshToken() {
    if (tokens && Date.now() < tokens.exp) return Promise.resolve(tokens.id);
    if (!tokens || !tokens.refresh) return Promise.reject(new Error("signed out"));
    return cognito("InitiateAuth", { AuthFlow: "REFRESH_TOKEN_AUTH", ClientId: CFG.CLIENT_ID, AuthParameters: { REFRESH_TOKEN: tokens.refresh } })
      .then(function (r) { saveTokens(r.AuthenticationResult, tokens.refresh); return tokens.id; });
  }
  function api(path, opts) {
    return freshToken().then(function (t) {
      opts = opts || {};
      opts.headers = Object.assign({ "Authorization": t, "Content-Type": "application/json" }, opts.headers || {});
      return fetch(CFG.API_BASE + path, opts);
    }).then(function (r) {
      if (r.status === 401) { signOut(); throw new Error("Please sign in again"); }
      return r.json().then(function (j) { if (!r.ok) throw new Error(j.message || j.error || "Request failed"); return j; });
    });
  }
  function signOut() { localStorage.removeItem("pv_tokens"); tokens = null; location.reload(); }

  // ---------------- Screens ----------------
  function show(id) {
    ["view-create", "view-usage"].forEach(function (v) { $(v).classList.toggle("hidden", v !== id); });
    $("nav-create").classList.toggle("active", id === "view-create");
    $("nav-usage").classList.toggle("active", id === "view-usage");
    if (id === "view-usage") loadUsage();
  }
  function startApp() {
    $("login").classList.add("hidden"); $("app").classList.remove("hidden");
    api("/api/me").then(function (me) { $("greeting").textContent = "Hello, " + (me.name || "there"); })
      .catch(function () { $("greeting").textContent = "Hello"; });
  }

  // ---------------- Characters and photos ----------------
  var charCount = 0;
  function addChar() {
    if ($("chars").children.length >= MAX_CHARS) { $("f-msg").textContent = "You can add up to " + MAX_CHARS + " characters."; return; }
    var id = "ch" + (++charCount), d = document.createElement("div");
    d.className = "photo-box char"; d.id = id;
    d.innerHTML = '<div class="char-head"><div class="pb-title">Character</div><button type="button" class="remove">Remove</button></div>' +
      '<input type="file" accept="image/jpeg,image/png,image/webp">' +
      '<input type="text" class="cname" placeholder="Name, for example Rahul">' +
      '<input type="text" class="crel" placeholder="Relation or role, for example younger brother, pet dog">';
    d.querySelector(".remove").onclick = function () { d.remove(); $("f-msg").textContent = ""; };
    $("chars").appendChild(d);
  }
  function okFile(f) {
    if (!f) return true;
    if (TYPES.indexOf(f.type) < 0) { $("f-msg").textContent = "Only jpeg, png and webp photos are allowed."; return false; }
    if (f.size > MAX_BYTES) { $("f-msg").textContent = "Each photo must be 8 MB or smaller."; return false; }
    return true;
  }
  // Bedrock accepts images up to 3.75 MB, so shrink photos before upload
  function shrink(file) {
    return createImageBitmap(file).then(function (bm) {
      var k = Math.min(1, 1600 / Math.max(bm.width, bm.height)), c = document.createElement("canvas");
      c.width = Math.round(bm.width * k); c.height = Math.round(bm.height * k);
      var g = c.getContext("2d"); g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
      g.drawImage(bm, 0, 0, c.width, c.height);
      return new Promise(function (ok, bad) {
        c.toBlob(function (b) { b ? ok(b) : bad(new Error("Could not read photo")); }, "image/jpeg", 0.85);
      });
    });
  }
  function uploadAll(place, chars) {
    var list = [];
    if (place) list.push({ kind: "place", file: place });
    chars.forEach(function (c) { list.push({ kind: "character", file: c.file, ref: c }); });
    if (!list.length) return Promise.resolve({});
    return Promise.all(list.map(function (x) { return shrink(x.file).then(function (b) { x.file = b; }); })).then(function () {
    var body = { files: list.map(function (x) { return { kind: x.kind, content_type: x.file.type, size: x.file.size }; }) };
    return api("/api/uploads", { method: "POST", body: JSON.stringify(body) }).then(function (r) {
      return Promise.all(r.files.map(function (slot, i) {
        return fetch(slot.upload_url, { method: "PUT", headers: { "Content-Type": slot.content_type }, body: list[i].file }).then(function (res) {
          if (!res.ok) throw new Error("Photo upload failed");
          list[i].key = slot.key;
        });
      })).then(function () { return list; });
    });
    });
  }

  // ---------------- Create ----------------
  function radio(name) { var e = document.querySelector('input[name="' + name + '"]:checked'); return e ? e.value : ""; }
  function submitForm(ev) {
    ev.preventDefault();
    var msg = $("f-msg"); msg.textContent = "";
    var topic = $("f-topic").value.trim(), story = $("f-story").value.trim();
    if (!topic && !story) { msg.textContent = "Please enter a topic or write a story."; return; }
    var place = $("place-file").files[0] || null;
    if (!okFile(place)) return;
    var chars = [], bad = false;
    Array.prototype.forEach.call($("chars").children, function (box) {
      var f = box.querySelector("input[type=file]").files[0];
      if (!f) return;
      if (!okFile(f)) { bad = true; return; }
      chars.push({ file: f, name: box.querySelector(".cname").value.trim(), relation: box.querySelector(".crel").value.trim() });
    });
    if (bad) return;
    var cs = radio("cs"), colors = [];
    if (cs === "custom") { colors = [$("c1").value, $("c2").value]; if ($("c3on").checked) colors.push($("c3").value); }
    $("make-btn").disabled = true; msg.textContent = chars.length || place ? "Uploading photos..." : "Starting...";
    uploadAll(place, chars).then(function (list) {
      var placeKey = null, charList = [];
      (list.forEach ? list : []).forEach(function (x) {
        if (x.kind === "place") placeKey = x.key;
        else charList.push({ image_key: x.key, name: x.ref.name, relation: x.ref.relation });
      });
      return api("/api/jobs", { method: "POST", body: JSON.stringify({
        topic: topic, story: story, language: $("f-lang").value, voice: $("f-voice").value,
        duration_seconds: parseInt($("f-dur").value, 10), tone: $("f-tone").value,
        subtitles: $("f-subs").checked, hook: $("f-hook").checked, music: $("f-music").checked,
        color_style: cs, colors: colors, image_mode: radio("im"), quality: radio("ql"),
        place_image_key: placeKey, characters: charList }) });
    }).then(function (r) { msg.textContent = ""; watch(r.job_id); })
      .catch(function (e) { msg.textContent = e.message; })
      .then(function () { $("make-btn").disabled = false; });
  }
  var STAGES = { created: 8, validated: 15, script: 35, assemble: 75, done: 100 };
  function watch(jobId) {
    $("progress").classList.remove("hidden"); $("prog-result").innerHTML = "";
    $("prog-title").textContent = "Making your video"; $("bar-fill").style.width = "8%";
    if (poller) clearInterval(poller);
    function tick() {
      api("/api/jobs/" + jobId).then(function (j) {
        $("bar-fill").style.width = (STAGES[j.stage] || 20) + "%";
        $("prog-msg").textContent = "Status: " + j.status;
        if (j.status === "DONE") {
          clearInterval(poller); $("bar-fill").style.width = "100%"; $("prog-title").textContent = "Your video is ready";
          $("prog-result").innerHTML = '<video controls playsinline src="' + j.download_url + '" style="width:100%;border-radius:14px;margin-top:8px"></video>' +
            '<a class="btn primary" style="display:block;text-align:center;text-decoration:none" href="' + j.download_url + '">Download</a>';
        } else if (j.status === "FAILED") {
          clearInterval(poller); $("prog-title").textContent = "Something went wrong";
          $("prog-msg").textContent = j.error || "The video could not be made.";
        }
      }).catch(function () {});
    }
    poller = setInterval(tick, 5000); tick();
  }

  // ---------------- Usage ----------------
  function esc(s) { var d = document.createElement("div"); d.textContent = s == null ? "" : String(s); return d.innerHTML; }
  function loadUsage() {
    api("/api/usage").then(function (u) {
      $("u-total").textContent = u.total_videos; $("u-month").textContent = u.videos_this_month;
      $("u-cost").textContent = "Rs " + u.estimated_total_cost_inr; $("u-per").textContent = "Rs " + u.estimated_per_video_inr;
      var LN = { bn: "Bengali", hi: "Hindi", en: "English" };
      $("u-list").innerHTML = u.videos.map(function (v) {
        var date = new Date(v.created_at * 1000).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
        var acts = v.video_url ? '<div class="acts"><button data-prev="' + esc(v.video_url) + '">Preview</button><a href="' + esc(v.download_url) + '">Download</a></div><div class="pv"></div>' : "";
        return '<div class="card vid"><div class="t">' + esc(v.topic) + '</div><div class="meta">' + date + " · " + (LN[v.language] || esc(v.language)) +
          " · " + Math.round(v.duration_seconds) + ' s · <span class="pill ' + esc(v.status) + '">' + esc(v.status) + "</span>" +
          (v.estimated_cost_inr != null ? " · about Rs " + v.estimated_cost_inr : "") + "</div>" + acts + "</div>";
      }).join("") || '<p class="muted">No videos yet.</p>';
      Array.prototype.forEach.call(document.querySelectorAll("[data-prev]"), function (b) {
        b.onclick = function () {
          var box = b.closest(".vid").querySelector(".pv");
          box.innerHTML = box.innerHTML ? "" : '<video controls playsinline autoplay src="' + b.getAttribute("data-prev") + '"></video>';
        };
      });
    }).catch(function (e) { $("u-list").innerHTML = '<p class="error">' + esc(e.message) + "</p>"; });
  }

  // ---------------- Init ----------------
  function init() {
    $("l-btn").onclick = signIn;
    $("l-pass").addEventListener("keydown", function (e) { if (e.key === "Enter") signIn(); });
    $("logout").onclick = signOut;
    $("nav-create").onclick = function () { show("view-create"); };
    $("nav-usage").onclick = function () { show("view-usage"); };
    $("add-char").onclick = addChar;
    $("create-form").onsubmit = submitForm;
    $("f-dur").oninput = function () { $("f-dur-out").textContent = $("f-dur").value; };
    Array.prototype.forEach.call(document.querySelectorAll('input[name="cs"]'), function (r) {
      r.onchange = function () { $("cs-custom").classList.toggle("hidden", radio("cs") !== "custom"); };
    });
    $("place-file").onchange = function () {
      var f = this.files[0], img = $("place-prev");
      if (f && okFile(f)) { img.src = URL.createObjectURL(f); img.classList.remove("hidden"); } else { img.classList.add("hidden"); }
    };
    runSplash(function () {
      $("splash").style.display = "none";
      if (tokens) startApp(); else $("login").classList.remove("hidden");
    });
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(function () {});
  }
  init();
})();
