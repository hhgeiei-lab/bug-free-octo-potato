from __future__ import annotations
from copy import deepcopy
from datetime import date

STORIES = [
    {
        'id': 'drama_rain_love',
        'title': 'لقاء تحت المطر: قصة حب وتحدي',
        'genre': 'دراما شبابية ورومانسية مؤثرة',
        'logline': 'شاب وفتاة يجمعهما موقف إنساني صدفة تحت المطر، ليتحول التحدي الصغير إلى قصة حب ملهمة.',
        'hook': 'في ليلة ممطرة، سقطت الأوراق واقتربت القلوب في ثوانٍ معدودة.',
        'footage_query': 'architecture',
        'script': 'في ليلة ممطرة، سقطت الأوراق واقتربت القلوب في ثوانٍ معدودة. التقى طارق وليلى صدفة تحت مظلة قديمة أمام مقهى صغير. كان طارق يحاول إنقاذ رسوماته المبتلة من العاصفة، بينما قدمت له ليلى مساعدتها بابتسامة دافئة. في تلك اللحظة القصيرة، تبادلا نظرات الإعجاب والحديث عن أحلامهما البسيطة في تصميم الفن الرقمي. مرت الأيام، وواجه كل منهما صعوبات كبيرة في عمله، لكن ذكرى ذلك اللقاء ظلت تدفعهما للأمام. اجتمعا مجدداً في المعرض السنوي للفنانين الشباب، وكأن المطر أعاد كتابة أقدارهما معاً. الحب الحقيقي يبدأ بموقف إنساني صادق، ويستمر بالإيمان المشترك بالأحلام. لا تنسوا الإعجاب والاشتراك في القناة للمزيد من القصص المؤثرة.',
        'scenes': [
            {'seconds': 10, 'beat': 'hook', 'visual_prompt': 'Cinematic vertical 9:16 shot of a young man and woman sharing an umbrella under street lights in a cozy city street at night, gentle rain falling, realistic emotional warmth, general audience, no logos.'},
            {'seconds': 10, 'beat': 'setup', 'visual_prompt': 'Close-up vertical 9:16 of young artists collaborating in a bright studio workspace, sharing sketches and smiling, authentic human connection, dramatic soft lighting, no text.'},
            {'seconds': 10, 'beat': 'escalation', 'visual_prompt': 'A young man looking thoughtfully out a city window during twilight, vertical 9:16 format, dramatic cinematic lighting, authentic emotional depth, high production value, no branding.'},
            {'seconds': 10, 'beat': 'discovery', 'visual_prompt': 'A young woman setting up an art exhibition display in a modern gallery, vertical 9:16 format, warm welcoming atmosphere, beautiful cinematography, no legible signs.'},
            {'seconds': 10, 'beat': 'resolution', 'visual_prompt': 'The young man and woman smiling together at a successful art show opening, vertical 9:16 format, golden hour cinematic mood, heartfelt romance and human connection, no logos.'}
        ]
    },
    {
        'id': 'action_thriller_signal',
        'title': 'الرسالة الغامضة: سباق مع الزمن',
        'genre': 'أكشن وإثارة تشويقية',
        'logline': 'مهندس شبكات يتلقى رسالة مشفرة تهدد بتعطيل المدينة، ويبدأ سباقاً محموماً لفك اللغز قبل فوات الأوان.',
        'hook': 'عندما توقفت جميع الشاشات فجأة، بدأ العد التنازلي الحقيقي.',
        'footage_query': 'cyber security hacker computer screens dark room',
        'script': 'عندما توقفت جميع الشاشات فجأة، بدأ العد التنازلي الحقيقي. كان زياد يعمل في نوبة الليل المتأخرة عندما ظهرت رسالة غامضة على شاشاته تحذر من انهيار نظام الطاقة الرئيسي في المدينة. لم يكن أمام سوى دقائق معدودة لتتبع مصدر الإشارة واختراق الجدار الناري قبل أن تظلم الشوارع بالكامل. بتركيز عالي وأعصاب حديدية، كتب سطور البرمجة الأخيرة لتجاوز الفخ الرقمي وإنقاذ الموقف في الثواني الأخيرة. الإصرار والشجاعة يصنعان الفارق عندما تكون المخاطرة في أعلى مستوياتها. اشترك في القناة للمزيد من أفلام الإثارة والتشويق القصيرة.',
        'scenes': [
            {'seconds': 10, 'beat': 'hook', 'visual_prompt': 'Vertical 9:16 cinematic shot of glowing lines of code and emergency red warning alerts flashing on multiple computer monitors in a dark control room.'},
            {'seconds': 10, 'beat': 'setup', 'visual_prompt': 'Close-up vertical 9:16 of a focused engineer typing rapidly on a backlit mechanical keyboard, tense atmospheric lighting, high tech aesthetic, no logos.'},
            {'seconds': 10, 'beat': 'escalation', 'visual_prompt': 'Vertical 9:16 view of city skyscrapers at night with some lights flickering and shutting down, dramatic thriller mood, suspenseful cinematography.'},
            {'seconds': 10, 'beat': 'discovery', 'visual_prompt': 'Vertical 9:16 shot of a decryption progress bar reaching one hundred percent on a dark screen, green success code, intense relief.'},
            {'seconds': 10, 'beat': 'resolution', 'visual_prompt': 'Vertical 9:16 cinematic shot of city lights stable and glowing brightly again, heroic victory tone, clean professional framing, no branding.'}
        ]
    },
    {
        'id': 'drama_success_journey',
        'title': 'خطوة نحو القمة: قصة كفاح ملهمة',
        'genre': 'دراما تحفيزية وتطوير ذات',
        'logline': 'شاب يواجه الفشل المتكرر في مشروعه الناشئ، لكن إيمانه بنفسه يحول الهزيمة إلى إنجاز تاريخي.',
        'hook': 'الفشل ليس نهاية الطريق، بل هو الشرارة الأولى لنجاح لا يُنسى.',
        'footage_query': 'entrepreneur working late office motivation success',
        'script': 'الفشل ليس نهاية الطريق، بل هو الشرارة الأولى لنجاح لا يُنسى. أمضى خليل ليالٍ طوالاً محاطاً بالكتب والملاحظات بعد أن أغلقت الأبواب في وجه مشروعه الأول. لم يستسلم للإحباط، بل أعاد صياغة فكرته طوّر مهاراته بصبر وعزيمة لا تكل. وفي صباح مشمس بعد عامين، وقف أمام لافتة شركته الخاصة وهي تضيء بفخر وسط المدينة. الأحلام الكبيرة تتطلب صبراً عظيماً وعملاً متواصلاً لا يتوقف. شاركنا رأيك في التعليقات واشترك للقناة لمتابعة قصص النجاح اليومية.',
        'scenes': [
            {'seconds': 10, 'beat': 'hook', 'visual_prompt': 'Vertical 9:16 inspiring cinematic shot of a determined young professional working at a desk filled with notes under warm desk lamp light, golden hour.'},
            {'seconds': 10, 'beat': 'setup', 'visual_prompt': 'Vertical 9:16 close-up of hands sketching a detailed business blueprint and strategy on paper, creative focus, natural lighting, high quality.'},
            {'seconds': 10, 'beat': 'escalation', 'visual_prompt': 'Vertical 9:16 shot of someone walking up long exterior modern stairs toward a bright sunlit glass building, symbol of ambition and upward journey.'},
            {'seconds': 10, 'beat': 'discovery', 'visual_prompt': 'Vertical 9:16 view of a modern team reviewing success metrics and charts on a large screen with smiles and handshake, professional uplifting tone.'},
            {'seconds': 10, 'beat': 'resolution', 'visual_prompt': 'Vertical 9:16 cinematic shot of a glowing office sign at twilight with a thriving workspace inside, inspirational success ambiance, no logos.'}
        ]
    }
]

def build_story(day: date | None = None) -> dict:
    selected_day = day or date.today()
    return deepcopy(STORIES[selected_day.toordinal() % len(STORIES)])

def story_package(story: dict) -> dict:
    return {
        'story_id': story['id'],
        'title': story['title'],
        'genre': story['genre'],
        'logline': story['logline'],
        'hook': story['hook'],
        'originality_note': 'Created as a new fictional story for this channel.',
        'visual_generation_note': 'Generated via Gemini script and optimized local video rendering pipeline with H.264 + AAC + faststart.',
        'scenes': story['scenes']
    }
