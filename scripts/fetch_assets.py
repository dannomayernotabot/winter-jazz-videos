"""Downloads the CC0 Poly Haven assets the scene uses into build/assets."""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
OUT = os.path.join(os.path.dirname(__file__), '..', 'build', 'assets'); UA = {'User-Agent': 'blender-scene-script'}
TEX = 'sandstone_blocks_05 yellow_brick brick_wall_12 brick_wall_006 brick_wall_09 roof_slates_02 stone_wall clay_roof_tiles_02 white_stucco snow_02 snow_03 snow_field_aerial asphalt_snow red_brick_03 brick_wall_10 factory_brick mixed_brick_wall weathered_plank_siding wood_peeling_paint_weathered dark_wooden_planks stone_brick_wall_001 bark_willow brown_leather leather_red_02 velour_velvet poly_wool_herringbone knitted_fleece curly_teddy_natural wood_table_001 painted_brick'.split()
MOD = 'covered_car fire_hydrant metal_trash_can barrel_03 fir_tree_01 fir_sapling fir_sapling_medium street_lamp_01 street_lamp_02 wine_bottles_01 wooden_display_shelves_01 wooden_bookshelf_worn book_encyclopedia_set_01 painted_wooden_bench wooden_crate_01 wicker_basket_01 wicker_basket_02 wooden_barrels_01 hanging_industrial_lamp modern_ceiling_lamp_01 croissant tea_set_01 round_wooden_table_01 WoodenChair_01 potted_plant_01 planter_box_01 wooden_lantern_01 Lantern_01 throw_pillows_01 strawberry_chocolate_cake bar_chair_round_01 standing_chalkboard_01 fancy_picture_frame_01 horse_statue_01'.split()
HDR = 'qwantani_dusk_2_puresky winter_evening snowy_park_01'.split()
def api(p): return json.load(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/' + p, headers=UA), timeout=60))
def get(url, path):
    if os.path.exists(path) and os.path.getsize(path): return 0
    os.makedirs(os.path.dirname(path), exist_ok=True); d = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read(); open(path + '.part', 'wb').write(d); os.replace(path + '.part', path); return len(d)
FONT = 'alfaslabone/AlfaSlabOne-Regular bebasneue/BebasNeue-Regular bungee/Bungee-Regular greatvibes/GreatVibes-Regular limelight/Limelight-Regular lobster/Lobster-Regular oldstandardtt/OldStandard-Bold'.split()
def fonts():
    """Sign lettering, all under the SIL Open Font License; three exact builds are kept in scripts/fonts."""
    import glob, shutil; d = OUT + '/fonts'; os.makedirs(d, exist_ok=True)
    for a in FONT: get(f'https://raw.githubusercontent.com/google/fonts/main/ofl/{a}.ttf', f'{d}/{a.split("/")[1]}.ttf')
    for p in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', '*.ttf')): shutil.copy(p, d)
def one(kind, a):
    try:
        f = api('files/' + a); n = 0
        if kind == 'tex':
            if 'Diffuse' not in f: f['Diffuse'] = f.get('coll1') or f.get('col_1') or f['coll2']
            for m, short in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough'), ('Displacement', 'disp')):
                if m in f: r = f[m].get('2k') or f[m]['1k']; e = r.get('jpg') or r['png']; n += get(e['url'], f'{OUT}/tex/{a}/{short}.' + e['url'].rsplit('.', 1)[1])
        elif kind == 'hdr': e = f['hdri']['4k']['hdr']; n += get(e['url'], f'{OUT}/hdri/{a}.hdr')
        else:
            r = f['blend'].get('1k') or f['blend'][min(f['blend'])]; b = r['blend']; n += get(b['url'], f'{OUT}/models/{a}/{a}.blend')
            for p, e in b.get('include', {}).items():
                q = os.path.normpath(f'{OUT}/models/{a}/{p}'); assert q.startswith(os.path.normpath(f'{OUT}/models/{a}')), p; n += get(e['url'], q)
        return f'{a} {n / 1e6:.1f}MB'
    except Exception as e: return f'{a} FAILED {e!r}'
if __name__ == '__main__':
    fonts(); jobs = [('tex', a) for a in TEX] + [('model', a) for a in MOD] + [('hdr', a) for a in HDR]
    with ThreadPoolExecutor(8) as ex: print(' | '.join(ex.map(lambda j: one(*j), jobs)))
