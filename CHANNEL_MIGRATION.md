# Channel identity: AI Cinema Studio

## Local channel identity

- **Name:** سينما الذكاء | AI Cinema Studio
- **Description:** قناة أفلام قصيرة وقصص سينمائية واقعية تُصنع بالكامل بالذكاء الاصطناعي. أفلام أصلية 100%، خالية من حقوق الطبع والنشر، في الدراما والتشويق والخيال العلمي القريب. لا تقليد، لا شخصيات محمية، فقط قصص أصيلة للجمهور العام.
- **Profile image:** `assets/channel-avatar-ai-cinema.png`
- **Banner image:** `assets/channel-banner-ai-cinema.png`
- **Handle:** `@AICinemaStudio`
- **Audience:** General audience; not made for kids.

The local identity files do not themselves change YouTube. In YouTube Studio, verify the channel name, profile image, banner, and description under **Customization** > **Profile**, then select **Publish** to save. The channel handle is a separate setting and is not changed by this project.

## Former catalog

The existing content has not been hidden or deleted by this project. In YouTube Studio > **Content**, review each item and select **Private** or **Unlisted** only if you choose to hide it. Use **Delete forever** only after you have decided to permanently remove a specific video and have any needed backup. Keep each video's audience designation accurate.

## Film-production limits and safeguards

`src/film_engine.py` prepares original fictional concepts, Arabic narration, and shot prompts for AI-generated cinematic short films. No photorealistic video-generation service is configured by default, so shot prompts are production directions. A finished MP4 is created only from matching rights-cleared video.

Review all story, visual, voice, music, and sound-effect rights before publishing. Original generation does not guarantee legal clearance, copyright-free status, monetization, or YouTube Partner Program acceptance. Disclose realistic altered or synthetic media as required by YouTube. No unauthorized imitation of named films, characters, scenes, dialogue, or soundtracks is intended.

## OAuth and publishing

OAuth access and YouTube Analytics remain owner-authorized. Publishing defaults off and is private-only after OAuth and explicit per-video approval. The daily task prepares drafts while the user is logged in; it does not change channel settings or publish automatically.
