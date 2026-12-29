/* Film page: chapters and the words, both of which move the film. A link such as film.html#t=16.6 starts there. */
{const film=$('yt-film'),d=JSON.parse($('#film-data').textContent);
$('.chap').style.setProperty('--n',d.chapters.length);
followFilm(film,{chapters:d.chapters,transcript:d.transcript,chaptersIn:$('.chap'),transcriptIn:$('.tran')});
const from=()=>{const t=/^#t=(\d+(\.\d+)?)$/.exec(location.hash);if(t)film.seek(+t[1])};
customElements.whenDefined('yt-film').then(from);addEventListener('hashchange',from)}
