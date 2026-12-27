"""Canonical Fujifilm & Ricoh GR film simulation recipes for Sony A7 Ultra.

Zero external dependencies (Python 3 stdlib only). Each ``FilmRecipe`` encodes:
  1. Continuous color-science parameters for the 3D LUT (``.cube``) and
     A7C II Creative Look (``.a7look``) compilers.
  2. A 3x3 RGB color matrix and tone-curve parameters compatible with the
     ``jegly/sonyalpha-film`` 10-bit gamma + Q10 matrix binary format.
  3. PMCA NVRAM fallback settings for ``voxivoid/recipe-lab-sony-pmca``
     ``format: 3`` recipe files on A7R II / A7 II / A7S II bodies.
"""

from __future__ import annotations

from dataclasses import dataclass

Matrix3x3 = tuple[
    tuple[float, float, float],
    tuple[float, float, float],
    tuple[float, float, float],
]
RGBTuple = tuple[float, float, float]


@dataclass(frozen=True)
class FilmRecipe:
    """Unified cross-generation film simulation recipe definition."""

    id: str
    name: str
    zh_name: str
    brand: str  # "Fujifilm" or "Ricoh GR"
    category: str
    description: str
    zh_description: str

    # Continuous color science parameters
    contrast: float
    saturation: float
    warmth: float
    tint: float
    shadow_lift: float
    highlight_rolloff: float
    matrix_3x3: Matrix3x3
    shadow_tint: RGBTuple
    highlight_tint: RGBTuple
    is_monochrome: bool

    # PMCA NVRAM fallback parameters (Recipe Lab format: 3)
    creative_style: str
    style_contrast: int
    style_saturation: int
    style_sharpness: int
    wb_mode: str
    wb_kelvin: int
    wb_ab: int
    wb_gm: int
    ev: float
    dro: str
    picture_effect: str
    gamma: str
    color_mode: str


_RECIPES_LIST: tuple[FilmRecipe, ...] = (
    # =========================================================================
    # Fujifilm (10 canonical recipes)
    # =========================================================================
    FilmRecipe(
        id="fuji-classic-chrome",
        name="Classic Chrome",
        zh_name="經典正片 (Classic Chrome)",
        brand="Fujifilm",
        category="Documentary / Street",
        description=(
            "Muted, editorial documentary color with desaturated reds/greens, "
            "deep teal-leaning blues, firm midtone contrast, and soft highlight rolloff."
        ),
        zh_description=(
            "低飽和紀實雜誌色調，紅綠收斂、藍調偏青，具紮實中灰反差與柔和的高光過渡。"
        ),
        contrast=1.18,
        saturation=0.78,
        warmth=0.04,
        tint=-0.02,
        shadow_lift=0.015,
        highlight_rolloff=0.14,
        matrix_3x3=(
            (0.96, 0.06, -0.02),
            (-0.02, 0.99, 0.03),
            (-0.04, 0.09, 0.95),
        ),
        shadow_tint=(-0.015, 0.005, 0.020),
        highlight_tint=(0.018, 0.010, -0.012),
        is_monochrome=False,
        creative_style="Neutral",
        style_contrast=2,
        style_saturation=-2,
        style_sharpness=0,
        wb_mode="Daylight",
        wb_kelvin=5600,
        wb_ab=2,
        wb_gm=-1,
        ev=0.0,
        dro="Lv3",
        picture_effect="Off",
        gamma="Still",
        color_mode="Autumn",
    ),
    FilmRecipe(
        id="fuji-classic-neg",
        name="Classic Negative",
        zh_name="經典負片 (Classic Neg)",
        brand="Fujifilm",
        category="Analog Negative / Street",
        description=(
            "Superia-inspired hard contrast color negative with punchy copper-reds, "
            "cyan-shifted shadows, warm cream highlights, and distinct hue separation."
        ),
        zh_description=(
            "靈感源自 Superia 負片，高反差硬朗階調，暗部帶青綠、高光偏暖奶油色且紅銅色極具辨識度。"
        ),
        contrast=1.28,
        saturation=0.88,
        warmth=0.05,
        tint=-0.03,
        shadow_lift=0.010,
        highlight_rolloff=0.16,
        matrix_3x3=(
            (1.06, -0.04, -0.02),
            (-0.04, 1.02, 0.02),
            (-0.05, 0.11, 0.94),
        ),
        shadow_tint=(-0.025, 0.015, 0.022),
        highlight_tint=(0.026, 0.014, -0.018),
        is_monochrome=False,
        creative_style="Deep",
        style_contrast=3,
        style_saturation=-1,
        style_sharpness=0,
        wb_mode="CustomK",
        wb_kelvin=5800,
        wb_ab=3,
        wb_gm=-2,
        ev=-0.3,
        dro="Lv2",
        picture_effect="Off",
        gamma="Still",
        color_mode="Pro",
    ),
    FilmRecipe(
        id="fuji-classic-cuban-neg",
        name="Classic Cuban Negative",
        zh_name="古巴負片 (Classic Cuban Neg)",
        brand="Fujifilm",
        category="Warm Street / Editorial",
        description=(
            "Sun-drenched warm amber Classic Negative derivative with lifted warm "
            "shadows, rich terracotta skin/brick tones, and nostalgic golden highlights."
        ),
        zh_description=(
            "經典負片的暖琥珀變體，日照感強烈，暗部微提且帶暖棕、高光呈懷舊金黃色。"
        ),
        contrast=1.24,
        saturation=0.92,
        warmth=0.12,
        tint=-0.04,
        shadow_lift=0.022,
        highlight_rolloff=0.18,
        matrix_3x3=(
            (1.08, -0.02, -0.06),
            (-0.02, 1.01, 0.01),
            (-0.06, 0.08, 0.98),
        ),
        shadow_tint=(0.018, 0.008, -0.015),
        highlight_tint=(0.038, 0.020, -0.026),
        is_monochrome=False,
        creative_style="Deep",
        style_contrast=2,
        style_saturation=0,
        style_sharpness=-1,
        wb_mode="CustomK",
        wb_kelvin=6300,
        wb_ab=4,
        wb_gm=-3,
        ev=-0.3,
        dro="Lv3",
        picture_effect="Off",
        gamma="Cine4",
        color_mode="Pro",
    ),
    FilmRecipe(
        id="fuji-nostalgic-neg",
        name="Nostalgic Negative",
        zh_name="懷舊負片 (Nostalgic Neg)",
        brand="Fujifilm",
        category="American New Color / Portrait",
        description=(
            "Amber-infused highlights paired with richly saturated shadow tones, "
            "gentle highlight compression, and 1970s American New Color warmth."
        ),
        zh_description=(
            "1970 年代美國新色彩攝影美學，高光帶有琥珀暖調、暗部色澤飽滿溫潤。"
        ),
        contrast=1.10,
        saturation=1.06,
        warmth=0.10,
        tint=0.01,
        shadow_lift=0.028,
        highlight_rolloff=0.20,
        matrix_3x3=(
            (1.05, 0.02, -0.07),
            (0.01, 1.00, -0.01),
            (-0.04, 0.04, 1.00),
        ),
        shadow_tint=(0.015, 0.005, -0.010),
        highlight_tint=(0.034, 0.018, -0.022),
        is_monochrome=False,
        creative_style="Autumn",
        style_contrast=1,
        style_saturation=1,
        style_sharpness=-1,
        wb_mode="CustomK",
        wb_kelvin=6000,
        wb_ab=3,
        wb_gm=1,
        ev=0.0,
        dro="Lv4",
        picture_effect="Off",
        gamma="Cine2",
        color_mode="Still",
    ),
    FilmRecipe(
        id="fuji-reala-ace",
        name="REALA ACE",
        zh_name="真實負片 (REALA ACE)",
        brand="Fujifilm",
        category="Faithful / All-Purpose",
        description=(
            "True-to-life color fidelity with crisp tonal separation, clean neutral "
            "whites, natural greens, and controlled highlight rolloff."
        ),
        zh_description=(
            "忠實還原自然色彩與銳利階調分離，白平衡乾淨、草木綠自然且高光控制均衡。"
        ),
        contrast=1.14,
        saturation=0.98,
        warmth=0.01,
        tint=0.00,
        shadow_lift=0.008,
        highlight_rolloff=0.12,
        matrix_3x3=(
            (1.01, 0.00, -0.01),
            (-0.01, 1.02, -0.01),
            (0.00, 0.01, 0.99),
        ),
        shadow_tint=(-0.004, 0.000, 0.006),
        highlight_tint=(0.005, 0.004, -0.004),
        is_monochrome=False,
        creative_style="Standard",
        style_contrast=1,
        style_saturation=0,
        style_sharpness=1,
        wb_mode="AWB",
        wb_kelvin=5500,
        wb_ab=0,
        wb_gm=0,
        ev=0.0,
        dro="Auto",
        picture_effect="Off",
        gamma="Still",
        color_mode="Still",
    ),
    FilmRecipe(
        id="fuji-velvia",
        name="Velvia / Vivid",
        zh_name="鮮豔正片 (Velvia)",
        brand="Fujifilm",
        category="Landscape / Slide",
        description=(
            "Iconic high-saturation slide film look with deep dramatic blacks, "
            "emerald greens, electric cobalt skies, and punchy magenta-red accents."
        ),
        zh_description=(
            "經典高飽和度風光正片，深邃黑位、翠綠山林與濃郁鈷藍天空，視覺張力十足。"
        ),
        contrast=1.30,
        saturation=1.34,
        warmth=0.02,
        tint=0.03,
        shadow_lift=0.000,
        highlight_rolloff=0.08,
        matrix_3x3=(
            (1.09, -0.06, -0.03),
            (-0.05, 1.10, -0.05),
            (-0.03, -0.05, 1.08),
        ),
        shadow_tint=(-0.008, -0.004, 0.014),
        highlight_tint=(0.010, 0.002, 0.008),
        is_monochrome=False,
        creative_style="Vivid",
        style_contrast=3,
        style_saturation=3,
        style_sharpness=1,
        wb_mode="Daylight",
        wb_kelvin=5400,
        wb_ab=1,
        wb_gm=1,
        ev=-0.3,
        dro="Off",
        picture_effect="Off",
        gamma="Still",
        color_mode="Vivid",
    ),
    FilmRecipe(
        id="fuji-provia",
        name="PROVIA / Standard",
        zh_name="標準正片 (PROVIA)",
        brand="Fujifilm",
        category="Standard / Balanced",
        description=(
            "Balanced everyday Fujifilm standard slide profile with natural contrast, "
            "pleasing skin tones, and clean color separation."
        ),
        zh_description=(
            "均衡百搭的富士標準正片風格，反差自然、膚色討喜且色彩過渡順滑。"
        ),
        contrast=1.08,
        saturation=1.04,
        warmth=0.01,
        tint=0.00,
        shadow_lift=0.006,
        highlight_rolloff=0.10,
        matrix_3x3=(
            (1.02, -0.01, -0.01),
            (-0.01, 1.02, -0.01),
            (-0.01, 0.00, 1.01),
        ),
        shadow_tint=(0.000, 0.000, 0.004),
        highlight_tint=(0.004, 0.003, -0.002),
        is_monochrome=False,
        creative_style="Standard",
        style_contrast=0,
        style_saturation=1,
        style_sharpness=0,
        wb_mode="AWB",
        wb_kelvin=5500,
        wb_ab=0,
        wb_gm=0,
        ev=0.0,
        dro="Auto",
        picture_effect="Off",
        gamma="Still",
        color_mode="Still",
    ),
    FilmRecipe(
        id="fuji-astia",
        name="ASTIA / Soft",
        zh_name="柔和正片 (ASTIA)",
        brand="Fujifilm",
        category="Portrait / Fashion",
        description=(
            "Smooth, luminous portrait slide rendering with gentle midtone gradation, "
            "rosy-peach skin rendition, and airy blue skies."
        ),
        zh_description=(
            "專為人像設計的柔和正片，階調綿密細膩、膚色透亮紅潤且天空清澈通透。"
        ),
        contrast=0.96,
        saturation=1.10,
        warmth=0.03,
        tint=0.02,
        shadow_lift=0.018,
        highlight_rolloff=0.16,
        matrix_3x3=(
            (1.03, 0.01, -0.04),
            (-0.01, 1.01, 0.00),
            (-0.02, 0.02, 1.00),
        ),
        shadow_tint=(0.006, 0.004, 0.010),
        highlight_tint=(0.014, 0.008, 0.004),
        is_monochrome=False,
        creative_style="Portrait",
        style_contrast=-1,
        style_saturation=1,
        style_sharpness=-1,
        wb_mode="AWB",
        wb_kelvin=5600,
        wb_ab=1,
        wb_gm=1,
        ev=0.3,
        dro="Lv3",
        picture_effect="Off",
        gamma="Still",
        color_mode="Still",
    ),
    FilmRecipe(
        id="fuji-eterna",
        name="ETERNA / Cinema",
        zh_name="電影風格 (ETERNA)",
        brand="Fujifilm",
        category="Cinema / Video",
        description=(
            "Low-contrast motion picture film stock with generous dynamic range, "
            "lifted cinematic shadows, gentle highlight rolloff, and restrained teal-slate palette."
        ),
        zh_description=(
            "低反差低飽和電影底片色調，暗部微提保留豐富細節、高光平順柔滑，適合影片與敘事攝影。"
        ),
        contrast=0.84,
        saturation=0.72,
        warmth=-0.02,
        tint=-0.02,
        shadow_lift=0.042,
        highlight_rolloff=0.24,
        matrix_3x3=(
            (0.94, 0.05, 0.01),
            (0.01, 0.97, 0.02),
            (-0.02, 0.07, 0.95),
        ),
        shadow_tint=(-0.012, 0.008, 0.016),
        highlight_tint=(0.010, 0.006, -0.008),
        is_monochrome=False,
        creative_style="Neutral",
        style_contrast=-3,
        style_saturation=-3,
        style_sharpness=-2,
        wb_mode="CustomK",
        wb_kelvin=5200,
        wb_ab=-1,
        wb_gm=-1,
        ev=0.0,
        dro="Lv5",
        picture_effect="Off",
        gamma="Cine4",
        color_mode="Cinema",
    ),
    FilmRecipe(
        id="fuji-acros-r",
        name="ACROS + R Filter",
        zh_name="ACROS 紅鏡黑白 (ACROS+R)",
        brand="Fujifilm",
        category="Monochrome / Fine Art",
        description=(
            "Ultra-rich monochrome simulation with virtual red filter darkening blue "
            "skies, luminous skin highlights, crisp micro-contrast, and smooth deep blacks."
        ),
        zh_description=(
            "富士招牌黑白底片搭配虛擬紅濾鏡，壓暗藍天、提亮暖色與膚色，黑位厚實且灰階綿密。"
        ),
        contrast=1.32,
        saturation=0.0,
        warmth=0.00,
        tint=0.00,
        shadow_lift=0.005,
        highlight_rolloff=0.14,
        matrix_3x3=(
            (0.48, 0.40, 0.12),
            (0.48, 0.40, 0.12),
            (0.48, 0.40, 0.12),
        ),
        shadow_tint=(0.000, 0.000, 0.000),
        highlight_tint=(0.000, 0.000, 0.000),
        is_monochrome=True,
        creative_style="B&W",
        style_contrast=3,
        style_saturation=0,
        style_sharpness=2,
        wb_mode="AWB",
        wb_kelvin=5500,
        wb_ab=0,
        wb_gm=0,
        ev=-0.3,
        dro="Lv2",
        picture_effect="Off",
        gamma="Still",
        color_mode="B&W",
    ),
    # =========================================================================
    # Ricoh GR (6 canonical recipes)
    # =========================================================================
    FilmRecipe(
        id="ricoh-gr-positive",
        name="GR Positive Film",
        zh_name="理光 GR 正片 (Positive Film)",
        brand="Ricoh GR",
        category="Street / Signature",
        description=(
            "The iconic Ricoh GR Positive Film look: deep moody blacks, punchy street "
            "contrast, rich warm-amber midtones, and slightly cool cyan-blue shadows."
        ),
        zh_description=(
            "理光 GR 靈魂正片風格，濃郁深沉的街拍反差，暗部微冷帶青、暖調色塊紮實有質感。"
        ),
        contrast=1.34,
        saturation=1.18,
        warmth=0.06,
        tint=-0.02,
        shadow_lift=0.004,
        highlight_rolloff=0.12,
        matrix_3x3=(
            (1.07, -0.02, -0.05),
            (-0.02, 1.03, -0.01),
            (-0.05, 0.06, 0.99),
        ),
        shadow_tint=(-0.016, 0.004, 0.020),
        highlight_tint=(0.022, 0.012, -0.016),
        is_monochrome=False,
        creative_style="Deep",
        style_contrast=3,
        style_saturation=2,
        style_sharpness=1,
        wb_mode="CustomK",
        wb_kelvin=5900,
        wb_ab=2,
        wb_gm=-1,
        ev=-0.3,
        dro="Lv2",
        picture_effect="Off",
        gamma="Still",
        color_mode="Pro",
    ),
    FilmRecipe(
        id="ricoh-gr-negative",
        name="GR Negative Film",
        zh_name="理光 GR 負片 (Negative Film)",
        brand="Ricoh GR",
        category="Street / Everyday",
        description=(
            "GR IIIx-era Negative Film palette: softly lifted matte shadows, gentle "
            "faded saturation, balanced amber-green midtones, and effortless daylight mood."
        ),
        zh_description=(
            "GR IIIx 世代人氣負片色調，暗部輕柔微提具空氣感，飽和度克制、日系街頭氛圍濃厚。"
        ),
        contrast=1.06,
        saturation=0.86,
        warmth=0.04,
        tint=-0.02,
        shadow_lift=0.030,
        highlight_rolloff=0.18,
        matrix_3x3=(
            (1.00, 0.03, -0.03),
            (-0.01, 1.01, 0.00),
            (-0.03, 0.06, 0.97),
        ),
        shadow_tint=(-0.008, 0.010, 0.014),
        highlight_tint=(0.020, 0.012, -0.012),
        is_monochrome=False,
        creative_style="Neutral",
        style_contrast=0,
        style_saturation=-1,
        style_sharpness=0,
        wb_mode="Daylight",
        wb_kelvin=5700,
        wb_ab=2,
        wb_gm=-1,
        ev=0.0,
        dro="Lv4",
        picture_effect="Off",
        gamma="Cine2",
        color_mode="Still",
    ),
    FilmRecipe(
        id="ricoh-gr-hi-bw",
        name="GR Hi-Contrast B&W",
        zh_name="理光 GR 高反差黑白 (Hi-Contrast B&W)",
        brand="Ricoh GR",
        category="Monochrome / Street",
        description=(
            "Daido Moriyama-inspired aggressive street monochrome with crushed blacks, "
            "steep S-curve midtones, and blistering bright highlights."
        ),
        zh_description=(
            "致敬森山大道美學的極致高反差街拍黑白，黑位濃重壓實、高光凌厲分明。"
        ),
        contrast=1.65,
        saturation=0.0,
        warmth=0.00,
        tint=0.00,
        shadow_lift=0.000,
        highlight_rolloff=0.05,
        matrix_3x3=(
            (0.30, 0.59, 0.11),
            (0.30, 0.59, 0.11),
            (0.30, 0.59, 0.11),
        ),
        shadow_tint=(0.000, 0.000, 0.000),
        highlight_tint=(0.000, 0.000, 0.000),
        is_monochrome=True,
        creative_style="B&W",
        style_contrast=3,
        style_saturation=0,
        style_sharpness=3,
        wb_mode="AWB",
        wb_kelvin=5500,
        wb_ab=0,
        wb_gm=0,
        ev=-0.7,
        dro="Off",
        picture_effect="HCMono",
        gamma="Still",
        color_mode="B&W",
    ),
    FilmRecipe(
        id="ricoh-gr-bleach-bypass",
        name="GR Bleach Bypass",
        zh_name="理光 GR 跳漂 (Bleach Bypass)",
        brand="Ricoh GR",
        category="Cinema / Gritty",
        description=(
            "Silver-retained bleach bypass look with metallic low saturation, "
            "hard dramatic contrast, cool steel shadows, and stark highlight sheen."
        ),
        zh_description=(
            "保留銀鹽質感的電影跳漂效果，極低飽和度搭配強烈硬調反差與冷峻金屬暗部。"
        ),
        contrast=1.42,
        saturation=0.42,
        warmth=-0.04,
        tint=-0.01,
        shadow_lift=0.012,
        highlight_rolloff=0.10,
        matrix_3x3=(
            (0.92, 0.07, 0.01),
            (0.02, 0.95, 0.03),
            (-0.01, 0.08, 0.93),
        ),
        shadow_tint=(-0.018, 0.002, 0.024),
        highlight_tint=(0.008, 0.010, 0.012),
        is_monochrome=False,
        creative_style="Neutral",
        style_contrast=3,
        style_saturation=-3,
        style_sharpness=2,
        wb_mode="CustomK",
        wb_kelvin=5000,
        wb_ab=-2,
        wb_gm=0,
        ev=-0.3,
        dro="Lv1",
        picture_effect="Off",
        gamma="Cine4",
        color_mode="Cinema",
    ),
    FilmRecipe(
        id="ricoh-gr-retro",
        name="GR Retro",
        zh_name="理光 GR 復古 (Retro)",
        brand="Ricoh GR",
        category="Vintage / Faded",
        description=(
            "Sun-faded vintage print look with warm sepia-amber highlights, "
            "lifted dusty shadows, muted blues, and softened contrast."
        ),
        zh_description=(
            "泛黃老照片復古韻味，暖茶色高光、微提灰霧感暗部與低飽和褪色藍調。"
        ),
        contrast=0.95,
        saturation=0.74,
        warmth=0.14,
        tint=-0.01,
        shadow_lift=0.045,
        highlight_rolloff=0.22,
        matrix_3x3=(
            (1.04, 0.04, -0.08),
            (0.02, 0.99, -0.01),
            (-0.04, 0.06, 0.98),
        ),
        shadow_tint=(0.022, 0.014, -0.018),
        highlight_tint=(0.040, 0.024, -0.030),
        is_monochrome=False,
        creative_style="Autumn",
        style_contrast=-1,
        style_saturation=-2,
        style_sharpness=-1,
        wb_mode="Shade",
        wb_kelvin=6500,
        wb_ab=4,
        wb_gm=-1,
        ev=0.0,
        dro="Lv4",
        picture_effect="Off",
        gamma="Cine2",
        color_mode="Autumn",
    ),
    FilmRecipe(
        id="ricoh-gr-cross-process",
        name="GR Cross Process",
        zh_name="理光 GR 正負逆沖 (Cross Process)",
        brand="Ricoh GR",
        category="Experimental / Lo-Fi",
        description=(
            "E-6 in C-41 cross-processed film signature with punchy contrast, "
            "emerald-cyan shadows, warm yellow-magenta highlights, and bold color shifts."
        ),
        zh_description=(
            "經典 E-6 / C-41 正負逆沖實驗色調，暗部偏翠青、高光帶暖黃洋紅，張力與戲劇感強烈。"
        ),
        contrast=1.32,
        saturation=1.16,
        warmth=0.03,
        tint=-0.06,
        shadow_lift=0.015,
        highlight_rolloff=0.12,
        matrix_3x3=(
            (1.05, -0.08, 0.03),
            (-0.06, 1.09, -0.03),
            (0.04, -0.06, 1.02),
        ),
        shadow_tint=(-0.035, 0.026, 0.022),
        highlight_tint=(0.036, 0.018, -0.028),
        is_monochrome=False,
        creative_style="Vivid",
        style_contrast=3,
        style_saturation=2,
        style_sharpness=0,
        wb_mode="CustomK",
        wb_kelvin=5700,
        wb_ab=2,
        wb_gm=-4,
        ev=0.0,
        dro="Lv2",
        picture_effect="Off",
        gamma="Still",
        color_mode="Vivid",
    ),
)


FILM_RECIPES: dict[str, FilmRecipe] = {recipe.id: recipe for recipe in _RECIPES_LIST}


def list_recipes(brand: str | None = None) -> list[FilmRecipe]:
    """Return all curated recipes, optionally filtered by brand.

    Accepts ``"Fujifilm"`` / ``"Ricoh GR"`` (case-insensitive) or None for all 16.
    """
    if brand is None:
        return list(_RECIPES_LIST)
    needle = brand.strip().lower()
    if not needle:
        return list(_RECIPES_LIST)
    return [r for r in _RECIPES_LIST if r.brand.lower() == needle]


def get_recipe(recipe_id: str) -> FilmRecipe:
    """Lookup a canonical recipe by its exact ID (case-insensitive)."""
    key = recipe_id.strip().lower()
    if key in FILM_RECIPES:
        return FILM_RECIPES[key]
    available = ", ".join(FILM_RECIPES.keys())
    raise KeyError(f"Unknown film recipe '{recipe_id}'. Available: {available}")
