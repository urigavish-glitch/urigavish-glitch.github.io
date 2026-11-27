"""Small shared presentation components; all assets are served locally."""
from html import escape

def paragraphs(text, formatter=escape):
    return ''.join('<p>'+formatter(part)+'</p>' for part in text.split('\n\n') if part.strip())

def platform_links(links):
    platforms=(('spotify','spotify','Spotify','ספוטיפיי'),('apple','applepodcasts','Apple Podcasts','אפל פודקאסטים'),('youtube','youtube','YouTube','יוטיוב'))
    return ''.join(
        '<a href="'+escape(links[key],quote=True)+'"><span class="platform-name">'
        '<img class="platform-icon" src="icons/'+icon+'.svg" width="28" height="28" alt="" aria-hidden="true">'
        '<span lang="en" dir="ltr">'+english+'</span></span><span>'+hebrew+'</span></a>'
        for key,icon,english,hebrew in platforms
    )
