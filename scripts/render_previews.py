#!/usr/bin/env python3
"""Compose five wallpaper previews with reusable device frames. Requires Pillow."""
import argparse
import io
import random
from pathlib import Path

from PIL import Image, ImageCms, ImageDraw, ImageFilter, ImageFont, ImageOps

WIDTH, HEIGHT = 1080, 1440
PAPER = '#f5f5f5'
PALE = '#ebf3ff'
FONTS = Path('/System/Library/Fonts/Supplemental')
CLOCK_FONT = FONTS.parent / 'Avenir Next.ttc'
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB'))


def font(size, role='regular'):
    names = {
        'mono': ('Courier New Bold.ttf', 'DejaVuSansMono-Bold.ttf'),
        'serif': ('Georgia.ttf', 'DejaVuSerif.ttf'),
        'regular': ('Arial.ttf', 'DejaVuSans.ttf'),
        'bold': ('Arial Bold.ttf', 'DejaVuSans-Bold.ttf'),
    }
    mac, fallback = names[role]
    return ImageFont.truetype(str(FONTS / mac) if (FONTS / mac).is_file() else fallback, size)


def read_wallpaper(path):
    with Image.open(path) as opened:
        photo = ImageOps.exif_transpose(opened)
        profile = photo.info.get('icc_profile')
        if profile:
            return ImageCms.profileToProfile(photo, io.BytesIO(profile), SRGB, outputMode='RGB')
        return photo.convert('RGB')


def crop(photo, size, top):
    width, height = photo.size
    ratio = size[0] / size[1]
    crop_width = min(width, height * ratio)
    crop_height = crop_width / ratio
    left = (width - crop_width) / 2
    y = (height - crop_height) * top
    return photo.resize(size, Image.Resampling.LANCZOS, box=(left, y, left + crop_width, y + crop_height))


def rounded_picture(page, photo, box, radius, top):
    x, y, w, h = box
    mask = Image.new('L', (w, h))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=255)
    page.paste(crop(photo, (w, h), top), (x, y), mask)


def round_box(draw, box, radius, fill, outline=None):
    draw.rounded_rectangle(box, radius, fill=fill, outline=outline)


def badge(page, label, y):
    draw = ImageDraw.Draw(page)
    face = font(28, 'serif')
    width = max(198, int(draw.textlength(label, font=face)) + 54)
    round_box(draw, (540 - width / 2, y, 540 + width / 2, y + 40), 20, '#111113')
    draw.text((540, y + 20), label, font=face, fill='white', anchor='mm')


def captions(page, label, top, bottom, footer, tone='#64646a'):
    badge(page, label, top)
    draw = ImageDraw.Draw(page)
    draw.text((540, bottom), footer, font=font(27, 'mono'), fill=tone, anchor='mm')


def clock(page, cx, y, time, date, size, ink=PALE):
    draw = ImageDraw.Draw(page)
    face = (ImageFont.truetype(str(CLOCK_FONT), size, index=2)
            if CLOCK_FONT.is_file() else font(size, 'bold'))
    draw.text((cx, y), date, font=font(max(14, size // 7), 'bold'), fill=ink, anchor='mt')
    draw.text((cx, y + max(25, size // 4)), time, font=face, fill=ink, anchor='mt')


def battery(draw, x, y, ink):
    round_box(draw, (x, y, x + 22, y + 11), 3, None, ink)
    round_box(draw, (x + 2, y + 2, x + 19, y + 9), 2, ink)
    draw.line((x + 24, y + 4, x + 24, y + 7), fill=ink, width=2)


def controls(draw, box, ink):
    x, y, w, h = box
    cy = y + h - 63
    left, right = x + 53, x + w - 53
    for cx in (left, right):
        round_box(draw, (cx - 23, cy - 23, cx + 23, cy + 23), 23, '#15223b', '#53617b')
    draw.polygon([(left - 6, cy - 10), (left + 6, cy - 10), (left + 3, cy - 3),
                  (left + 3, cy + 11), (left - 3, cy + 11), (left - 3, cy - 3)], fill=ink)
    round_box(draw, (right - 10, cy - 6, right + 10, cy + 8), 3, ink)
    round_box(draw, (right - 4, cy - 9, right + 4, cy - 5), 2, ink)
    draw.ellipse((right - 4, cy - 3, right + 4, cy + 5), fill='#15223b')
    round_box(draw, (x + w / 2 - 48, y + h - 16, x + w / 2 + 48, y + h - 12), 2, ink)


def device(page, photo, box, kind, time, date, top):
    x, y, w, h = box
    radius, rim = {'phone': (80, 17), 'tablet': (47, 25), 'outer': (38, 10), 'inner': (44, 12)}[kind]
    draw = ImageDraw.Draw(page)
    if kind == 'phone':
        for side, yy, hh in ((x - 4, y + 196, 40), (x - 4, y + 251, 64), (x - 4, y + 330, 64),
                             (x + w - 2, y + 276, 100)):
            round_box(draw, (side, yy, side + 6, yy + hh), 3, '#72747b', '#a2a3a8')
    if kind == 'outer':
        round_box(draw, (x - 6, y + 6, x + 22, y + h - 6), 8, '#474951', '#b8b9bf')
    for inset, shade, edge in ((0, '#777982', '#a6a7ad'), (2, '#b7b9c0', '#dadbe0'),
                               (4, '#51525a', '#777983'), (6, '#14151a', '#292a32'),
                               (8, '#07080a', None)):
        round_box(draw, (x+inset, y+inset, x+w-inset, y+h-inset), radius-inset, shade, edge)
    screen = (x+rim, y+rim, w-2*rim, h-2*rim)
    rounded_picture(page, photo, screen, radius-rim+1, top)
    draw = ImageDraw.Draw(page)
    sx, sy, sw, sh = screen
    cx = x + w // 2
    if kind == 'phone':
        round_box(draw, (cx-53, sy+16, cx+53, sy+53), 19, '#06070a')
        draw.ellipse((cx+30, sy+28, cx+42, sy+40), fill='#18243a')
        battery(draw, sx+sw-66, sy+29, PALE)
        clock(page, cx, sy+91, time, date, 136)
        controls(draw, screen, PALE)
    else:
        if kind == 'tablet':
            draw.ellipse((cx-3, y+11, cx+3, y+17), fill='#252b40')
        elif kind == 'outer':
            draw.ellipse((sx+sw-29, sy+12, sx+sw-15, sy+26), fill='#0a0c11')
        else:
            draw.line((cx-2, y+2, cx-2, y+7), fill='#292a32', width=2)
            draw.line((cx-2, y+h-7, cx-2, y+h-2), fill='#292a32', width=2)
        clock(page, cx, sy+(55 if kind == 'tablet' else 36), time, date,
              {'tablet': 84, 'outer': 64, 'inner': 76}[kind])


def lock_cover(photo, args):
    """Render a floating lock-screen card with a backdrop derived from the artwork."""
    color_field = crop(photo, (108, 144), .5).filter(ImageFilter.GaussianBlur(21))
    color_field = color_field.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    tint = Image.new('RGB', color_field.size)
    ramp = []
    for y in range(144):
        for x in range(108):
            weight = (x / 107) ** 1.6 * (y / 143) ** 1.8
            ramp.append(tuple(round(a + (b-a)*weight)
                              for a, b in zip((23, 31, 45), (230, 190, 177))))
    tint.putdata(ramp)
    page = Image.blend(color_field, tint, .46).resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC)
    shadow = Image.new('L', page.size)
    ImageDraw.Draw(shadow).rounded_rectangle((248, 155, 810, 1327), radius=73, fill=163)
    page.paste('#0b1624', (0, 0, WIDTH, HEIGHT), shadow.filter(ImageFilter.GaussianBlur(35)))
    rounded_picture(page, photo, (272, 140, 536, 1160), 68, args.lock_crop)
    draw = ImageDraw.Draw(page)
    ink = '#f8e7e8'
    rounded = FONTS.parent / 'SFNSRounded.ttf'
    time_face = ImageFont.truetype(str(rounded), 151) if rounded.is_file() else font(151, 'bold')
    if rounded.is_file():
        axes = time_face.get_variation_axes()
        time_face.set_variation_by_axes([690 if axis['name'] == b'Weight' else axis['default']
                                        for axis in axes])
    draw.text((540, 294), args.time, font=time_face, fill=ink, anchor='mt',
              stroke_width=1, stroke_fill='#41495d')
    return page


def render(args):
    photo = read_wallpaper(args.source)
    variants = Path(args.wallpapers) if args.wallpapers else None
    names = {'phone': 'iphone', 'tablet': 'ipad-landscape', 'outer': 'fold-outer',
             'inner': 'fold-inner', 'square': 'moments'}
    art = {key: read_wallpaper(variants / f'{name}.jpg') if variants else photo
           for key, name in names.items()}
    top = {key: .5 for key in names}
    top.update({key: args.phone_crop if key in ('phone', 'outer') else args.wide_crop
                for key in names} if not variants else {})
    cards = {key: Image.new('RGB', (WIDTH, HEIGHT), PAPER)
             for key in ('iphone', 'ipad', 'fold', 'moments')}

    phone = cards['iphone']
    device(phone, art['phone'], (293, 209, 494, 1022), 'phone', args.time, args.date, top['phone'])
    captions(phone, args.phone_label, 106, 1302, args.footer)

    ipad = cards['ipad']
    device(ipad, art['tablet'], (87, 367, 906, 692), 'tablet', args.time, args.date, top['tablet'])
    captions(ipad, '*IPAD*', 201, 1216, args.footer)

    fold = cards['fold']
    device(fold, art['outer'], (50, 490, 322, 458), 'outer', args.time, args.date, top['outer'])
    device(fold, art['inner'], (398, 490, 640, 458), 'inner', args.time, args.date, top['inner'])
    draw = ImageDraw.Draw(fold)
    for x, label in ((211, 'OUTER DISPLAY'), (718, 'INNER DISPLAY')):
        draw.text((x, 987), label, font=font(16, 'mono'), fill='#64646a', anchor='mm')
    captions(fold, '*DUO · FOLD*', 265, 1133, args.footer)

    square = cards['moments']
    draw = ImageDraw.Draw(square)
    round_box(draw, (175, 266, 906, 1113), 36, '#ffffff')
    rounded_picture(square, art['square'], (175, 266, 731, 700), 36, top['square'])
    round_box(draw, (693, 839, 868, 1014), 22, '#ffffff')
    rounded_picture(square, art['square'], (700, 846, 161, 161), 16, top['square'])
    draw.text((200, 1015), 'MOMENTS', font=font(23, 'bold'), fill='#20212a', anchor='lm')
    draw.text((877, 1042), 'PROFILE COVER', font=font(17, 'mono'), fill='#64646a', anchor='rm')
    captions(square, '*SQUARE*', 155, 1224, args.footer)

    cards['local'] = lock_cover(photo, args)

    args.output.mkdir(parents=True, exist_ok=True)
    display_order = ('local', 'iphone', 'ipad', 'fold', 'moments')
    for index, name in enumerate(display_order, start=1):
        cards[name].save(args.output / f'{index:02d}-{name}-display.jpg', quality=95, subsampling=0,
                  icc_profile=SRGB.tobytes())


def fraction(value):
    number = float(value)
    if not 0 <= number <= 1:
        raise argparse.ArgumentTypeError('expected a crop anchor from 0 to 1')
    return number


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--wallpapers', type=Path, help='Folder of matching clean JPG variants')
    parser.add_argument('--footer', default='Wallpaper Collection')
    parser.add_argument('--phone-label', default='*PHONE*')
    parser.add_argument('--date', default='Monday, January 1')
    parser.add_argument('--time', help='Clock time for all previews (default: a random 24-hour time)')
    parser.add_argument('--wide-crop', type=fraction, default=.5)
    parser.add_argument('--phone-crop', type=fraction, default=.5)
    parser.add_argument('--lock-crop', type=fraction, default=.5)
    args = parser.parse_args()
    if args.time is None:
        hour, minute = divmod(random.randrange(24 * 60), 60)
        args.time = f'{hour:02d}:{minute:02d}'
    render(args)
