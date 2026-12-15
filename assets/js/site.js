/*
    Small interactions: email link, language menu, and highlighting
    the current section in the navigation.
*/
(function () {
    // Email: assembled here so the address is not in the HTML source ------
    document.querySelectorAll('[data-user][data-domain]').forEach(function (link) {
        var address = link.dataset.user + '@' + link.dataset.domain;
        link.href = 'mailto:' + address;
        if (link.hasAttribute('data-show-address')) link.querySelector('span').textContent = address;
    });

    // Language menu: keep the current section when switching, close on outside click
    var langMenu = document.querySelector('.lang-menu');
    if (langMenu) {
        langMenu.querySelectorAll('[data-lang-link]').forEach(function (link) {
            link.addEventListener('click', function () {
                if (location.hash) link.href = link.href.split('#')[0] + location.hash;
            });
        });
        document.addEventListener('click', function (event) {
            if (!langMenu.contains(event.target)) langMenu.removeAttribute('open');
        });
    }

    // Highlight the section currently in view --------------------------------
    var links = Array.prototype.slice.call(document.querySelectorAll('.nav-links a'));
    if (!('IntersectionObserver' in window)) return;

    var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (!entry.isIntersecting) return;
            links.forEach(function (link) {
                if (link.getAttribute('href') === '#' + entry.target.id) {
                    link.setAttribute('aria-current', 'true');
                } else {
                    link.removeAttribute('aria-current');
                }
            });
        });
    }, { rootMargin: '-40% 0px -55% 0px' });

    links.forEach(function (link) {
        var section = document.querySelector(link.getAttribute('href'));
        if (section) observer.observe(section);
    });
})();
