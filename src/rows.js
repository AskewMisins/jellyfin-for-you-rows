/*
 * For You Rows: puts the recommendation rows under "Next Up" on Jellyfin's home screen.
 * If anything goes wrong, the home screen simply stays the way Jellyfin made it.
 */
(() => {
  'use strict';

  const KEEP_FOR = 15 * 60 * 1000;
  const WAIT_AFTER_ERROR = 20 * 1000;

  let rows = null;
  let rowsOf = '';
  let loadedAt = 0;
  let busy = false;
  let timer = 0;

  const api = () => window.ApiClient;
  const escape = (text) => String(text ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

  const homeSections = () =>
    [...document.querySelectorAll('.homeSectionsContainer')].find(
      (el) => el.offsetParent !== null && el.querySelector('.section1'),
    );

  async function load() {
    const user = api().getCurrentUserId();
    if (rows && rowsOf === user && Date.now() - loadedAt < KEEP_FOR) return rows;

    const answer = await api().getJSON(api().getUrl('ForYouRows/Rows'));
    // Jellyfin can answer with "Title" or "title", depending on its settings
    const read = (o, name) => o[name] ?? o[name[0].toUpperCase() + name.slice(1)];
    rows = answer.map((row) => ({
      key: read(row, 'key'),
      title: read(row, 'title'),
      items: read(row, 'items').map((item) => ({
        id: read(item, 'id'),
        name: read(item, 'name'),
        year: read(item, 'year'),
        type: read(item, 'type'),
      })),
    }));
    rowsOf = user;
    loadedAt = Date.now();
    return rows;
  }

  // The same HTML Jellyfin makes for its own cards, so themes and the play button work.
  function cardHtml(item, index, server) {
    const isShow = item.type === 'Series';
    const name = escape(item.name);
    const link = `#/details?id=${escape(item.id)}&amp;serverId=${escape(server)}`;
    const image = escape(
      api().getUrl(`Items/${item.id}/Images/Primary`, { fillHeight: 426, fillWidth: 284, quality: 90 }),
    );
    const data =
      `data-id="${escape(item.id)}" data-serverid="${escape(server)}" ` +
      `data-type="${escape(item.type)}" data-isfolder="${isShow}"`;

    return `
<div class="card overflowPortraitCard" data-index="${index}" ${data} data-mediatype="${isShow ? 'Unknown' : 'Video'}" data-context="home">
  <div class="cardBox cardBox-bottompadded">
    <div class="cardScalable">
      <div class="cardPadder cardPadder-overflowPortrait"></div>
      <a href="${link}" data-action="link" class="cardImageContainer coveredImage cardContent itemAction"
         role="img" aria-label="${name}" style="background-image:url(&quot;${image}&quot;)"></a>
      <button is="paper-icon-button-light" data-action="play" title="Play"
              class="cardOverlayButton cardOverlayButton-br itemAction paper-icon-button-light">
        <span class="material-icons cardOverlayButtonIcon play_arrow" aria-hidden="true"></span>
      </button>
    </div>
    <div class="cardText cardTextCentered cardText-first">
      <bdi><a href="${link}" ${data} class="itemAction textActionButton" data-action="link" title="${name}">${name}</a></bdi>
    </div>
    <div class="cardText cardTextCentered cardText-secondary"><bdi>${escape(item.year || '')}</bdi></div>
  </div>
</div>`;
  }

  function rowHtml(row, server) {
    const cards = row.items.map((item, index) => cardHtml(item, index, server)).join('');
    return `
<div class="verticalSection forYouRow" data-row="${escape(row.key)}">
  <div class="sectionTitleContainer sectionTitleContainer-cards padded-left">
    <h2 class="sectionTitle sectionTitle-cards">${escape(row.title)}</h2>
  </div>
  <div is="emby-scroller" class="padded-top-focusscale padded-bottom-focusscale" data-centerfocus="true" data-scroll-mode-x="custom">
    <div is="emby-itemscontainer" class="itemsContainer scrollSlider focuscontainer-x" style="white-space:nowrap">${cards}</div>
  </div>
</div>`;
  }

  async function show() {
    const onHome = /^#?\/?home/.test(location.hash.replace('#/', ''));
    const user = api()?.getCurrentUserId?.();
    if (busy || !onHome || !user) return;

    const home = homeSections();
    if (!home) return;
    const old = home.querySelector(':scope > .forYouRows');
    if (old?.dataset.user === user) return;

    busy = true;
    try {
      const loaded = await load();
      old?.remove();
      const box = document.createElement('div');
      box.className = 'forYouRows';
      box.dataset.user = rowsOf;
      box.innerHTML = loaded.map((row) => rowHtml(row, api().serverId())).join('');
      if (home.isConnected && !home.querySelector(':scope > .forYouRows')) {
        home.querySelector(':scope > .section1').after(box);
      }
    } catch (error) {
      console.warn('For You Rows:', error?.status || error);
      loadedAt = 0;
      await new Promise((resolve) => setTimeout(resolve, WAIT_AFTER_ERROR));
    } finally {
      busy = false;
    }
  }

  // Jellyfin builds its pages itself, so look again whenever something changes.
  const soon = () => {
    clearTimeout(timer);
    timer = setTimeout(show, 150);
  };
  new MutationObserver(soon).observe(document.documentElement, { childList: true, subtree: true });
  window.addEventListener('hashchange', soon);
  soon();
})();
