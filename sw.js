/* 주식 올인원 — 서비스 워커
   정책
   - 문서(HTML)는 network-first: 새 버전을 올리면 다음 실행에서 바로 반영된다.
   - assets/* 정적 파일은 stale-while-revalidate.
   - 환율 API 등 외부 도메인 요청은 브라우저에 그대로 맡긴다(캐시하지 않는다). */

var VERSION = 'stock-mate-v2';
var CORE = [
  './',
  './index.html',
  './manifest.webmanifest',
  './assets/icon-192.png',
  './assets/icon-512.png',
  './assets/apple-touch-icon.png'
];
var NETWORK_TIMEOUT = 4000;

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(VERSION).then(function (cache) {
      return cache.addAll(CORE).catch(function () {}).then(function () {
        return self.skipWaiting();
      });
    })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (key) {
        if (key !== VERSION) return caches.delete(key);
        return null;
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

function fromCache(request, fallbackUrl) {
  return caches.match(request).then(function (hit) {
    if (hit) return hit;
    if (fallbackUrl) return caches.match(fallbackUrl);
    return undefined;
  });
}

function timeout(ms) {
  return new Promise(function (resolve, reject) {
    setTimeout(function () { reject(new Error('timeout')); }, ms);
  });
}

function networkFirst(request) {
  return caches.open(VERSION).then(function (cache) {
    return Promise.race([
      fetch(request).then(function (response) {
        if (response && response.ok) cache.put(request, response.clone());
        return response;
      }),
      timeout(NETWORK_TIMEOUT).then(function () {
        return fromCache(request, './index.html').then(function (hit) {
          return hit || fetch(request);
        });
      })
    ]).catch(function () {
      return fromCache(request, './index.html').then(function (hit) {
        return hit || Response.error();
      });
    });
  });
}

function staleWhileRevalidate(request) {
  return caches.open(VERSION).then(function (cache) {
    return cache.match(request).then(function (hit) {
      var network = fetch(request).then(function (response) {
        if (response && response.ok) cache.put(request, response.clone());
        return response;
      }).catch(function () { return hit; });
      return hit || network;
    });
  });
}

self.addEventListener('fetch', function (event) {
  var request = event.request;
  if (request.method !== 'GET') return;

  var url = new URL(request.url);
  if (url.origin !== self.location.origin) return;   // 환율 API 등 외부 요청은 그대로 통과

  if (request.mode === 'navigate' || /\/data\/.*\.json$/.test(url.pathname)) {
    event.respondWith(networkFirst(request));
    return;
  }
  if (/\/assets\//.test(url.pathname)) {
    event.respondWith(staleWhileRevalidate(request));
    return;
  }
  if (/manifest\.webmanifest$/.test(url.pathname)) {
    event.respondWith(staleWhileRevalidate(request));
  }
});
