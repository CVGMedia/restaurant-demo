# Website offertemotor.com

Files: `index.html` (home), `privacy.html`, `bedankt.html` (after the form), `styles.css`, `fonts/` (self-hosted Inter),
`favicon.svg`, `netlify.toml`, `robots.txt`, `sitemap.xml`.

## Publish (first time, ~30 minutes)

1. **Fill in your details**: open `details.json` with Notepad, fill in every value (see examples in `build.py`), save.
2. **Build**: in a terminal in this folder run `python build.py`. It creates `offertemotor-site.zip` (and the folder `dist`)
   and refuses while a value is empty. Do not zip it yourself: Windows' own zip makes files Netlify rejects.
3. **Netlify account**: sign up free at netlify.com.
4. **Upload**: Netlify → *Drop new files* → choose `offertemotor-site.zip` → *Publish*.
5. **Turn on the form**: Site configuration → Forms → *Enable form detection*. Then upload `dist` once more
   (Deploys → drag `dist` again). Add a notification: Forms → Form notifications → Email → your address.
6. **Test**: open the temporary `….netlify.app` address, fill in the demo form, check you get the email.

## Connect offertemotor.com (Combell)

1. Netlify → Domain management → *Add a domain* → `offertemotor.com` → choose **external DNS**.
   Netlify now shows the records to create (an A record for `offertemotor.com` and a CNAME for `www`).
2. Combell → My Combell → *DNS & domain names* → offertemotor.com → *DNS records*:
   - A record, host `@` (empty), value: the IP Netlify shows
   - CNAME, host `www`, value: your `….netlify.app` address
   Remove any existing A/CNAME records for `@` and `www` that point elsewhere (Combell parking page).
3. Wait 15 minutes to a few hours. Netlify then activates HTTPS automatically (Domain management → HTTPS).

## Changing text later
Edit the HTML here (or ask Claude), run `python build.py` again, then Netlify → *Drop new files* → `offertemotor-site.zip` → *Publish*.
