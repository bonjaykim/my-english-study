const search = document.querySelector('#search');
const level = document.querySelector('#level');
const cards = [...document.querySelectorAll('.card[data-search]')];
const topics = [...document.querySelectorAll('[data-filter-topic]')];
const initialTopic = new URLSearchParams(location.search).get('topic');
let topic = topics.some(button => button.dataset.filterTopic === initialTopic) ? initialTopic : '';
function filterVideos() {
  const query = search.value.trim().toLocaleLowerCase();
  let count = 0;
  for (const card of cards) {
    const show = card.dataset.search.includes(query) && (!topic || card.dataset.topic === topic) && (!level.value || card.dataset.level === level.value);
    card.hidden = !show;
    count += Number(show);
  }
  topics.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.filterTopic === topic)));
  document.querySelector('#all-topics').setAttribute('aria-pressed', String(!topic));
  document.querySelector('#count').textContent = `${count}개의 학습 자료`;
  document.querySelector('#empty').hidden = count > 0;
}
topics.forEach(button => button.addEventListener('click', () => { topic = button.dataset.filterTopic; filterVideos(); }));
document.querySelector('#all-topics').addEventListener('click', () => { topic = ''; filterVideos(); });
search.addEventListener('input', filterVideos);
level.addEventListener('change', filterVideos);
filterVideos();
