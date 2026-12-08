Сюди кладеться локальний бандл Plotly.js (швидше за CDN, проблема №3 зі списку):

  curl -L -o app/static/vendor/plotly.min.js https://cdn.plot.ly/plotly-2.32.0.min.js

Якщо файлу немає, сторінка автоматично підключає Plotly із CDN.
