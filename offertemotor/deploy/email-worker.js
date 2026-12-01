// Cloudflare Email Worker: forwards every email sent to *@REPLY_DOMAIN to OfferteMotor.
// Setup: Cloudflare dashboard -> Email -> Email Routing -> catch-all rule -> "Send to a Worker" (this one).
// Worker secrets/vars: APP_URL (e.g. https://app.example.com), INBOUND_SECRET (same value as on the server).
// Not yet run live: send yourself a test mail after deploying and check the server log.
export default {
  async email(message, env, ctx) {
    const raw = await new Response(message.raw).arrayBuffer();
    const res = await fetch(`${env.APP_URL}/inbound/email`, {
      method: "POST",
      headers: {
        "Content-Type": "message/rfc822",
        "X-Inbound-Secret": env.INBOUND_SECRET,
        "X-Envelope-To": message.to,   // the real recipient, including BCC addresses
      },
      body: raw,
    });
    if (!res.ok) {
      // Makes the sending server retry later instead of silently losing the mail.
      throw new Error(`OfferteMotor returned ${res.status}`);
    }
  },
};
