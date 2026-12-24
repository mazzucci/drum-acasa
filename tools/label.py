"""Notes what stands beside the road, every ~45 m, from two drives (July 2016 and February 2017).

Photos: KartaView contributors, CC BY-SA 4.0. Only the notes go into the game, never the photos.
"""
import json,os,base64,urllib.request,urllib.error,time,sys,concurrent.futures as cf
from route import LAB as D
key=None
for l in open(os.path.expanduser(os.environ['GEMINI_ENV'])):
    l=l.strip().removeprefix('export ')
    if '=' in l and 'KEY' in l.split('=')[0]: key=l.split('=',1)[1].strip().strip('"\'')
E=lambda *a:{'type':'string','enum':list(a)}
O=lambda **k:{'type':'object','properties':k,'required':list(k)}
house=O(distance_m={'type':'number'},setback_m={'type':'number'},storeys={'type':'integer'},wall=E('white','cream','yellow','orange','pink','green','blue','gray','brown_wood','stone','brick'),roof=E('red_tile','brown_tile','dark_metal','rusty_metal','gray_metal','green_metal','blue_metal','asbestos_gray'),kind=E('old_house','two_storey_house','modern_villa','chalet','guesthouse','apartment_block','shed','shop','gas_station','church','industrial'))
side=O(barrier=E('none','rail_yellow','rail_steel','parapet_stone','parapet_blocks','posts_white','barrier_concrete','bridge_rail_yellow','bridge_rail_steel'),barrier_from_m={'type':'number'},barrier_to_m={'type':'number'},retaining_wall_height_m={'type':'number'},rock_cut={'type':'boolean'},fence=E('none','wood_pickets','wood_brown','wood_rails','metal_red','metal_green','wire','concrete_columns','masonry_wall'),poles=E('none','concrete','wood','lattice_concrete'),verge=E('mown_grass','tall_grass_flowers','gravel','bare_earth','ditch','paved_sidewalk'),verge_width_m={'type':'number'},beyond=E('spruce_forest','beech_forest','mixed_forest','riverside_trees','bushes','meadow','garden','orchard','yard','parking','river','lake'),terrain=E('steep_up','up','flat','down','steep_down'),tree_edge_distance_m={'type':'number'},houses={'type':'array','items':house})
sign=O(kind=E('chevron_right','chevron_left','curve_warning','other_warning','speed_30','speed_40','speed_50','speed_60','speed_70','no_overtaking','end_of_restriction','village_entry','village_exit','km_stone','direction','parking','pedestrian_crossing','bus_stop','other'),side=E('left','right'),distance_m={'type':'number'},text={'type':'string'})
schema=O(left=side,right=side,center_line=E('none','solid','dashed','double'),edge_line_left=E('none','solid','dashed'),edge_line_right=E('none','solid','dashed'),surface=E('dark_smooth','gray_worn','cracked','patched'),road_width_m={'type':'number'},signs={'type':'array','items':sign},on_bridge={'type':'boolean'},landmark={'type':'string'},confidence={'type':'number'})
A=json.load(open(D+'photos.json'));T=lambda s:[(p['d'],p['off'],f"ph/{s}/{p['i']:05d}.jpg",p['id']) for p in A if p['seq']==s and os.path.exists(f"{D}ph/{s}/{p['i']:05d}.jpg")]
V=T('8795');W=T('50422');V=[w for w in W if w[0]<V[0][0]-20]+V    # the July drive joins the road 5 km out of Ploiesti
prompt='''We are rebuilding a real Romanian mountain road (DN1A, Ploiesti to Cheia) for a driving game and need exact facts. Both photos look in the direction of travel at almost the same spot: the first in July 2016, the second (if there is one) in February 2017, when bare trees reveal fences and buildings. Describe the strip of road from the camera to 50 m ahead, left and right separately.
Warnings: the photos are taken through a windshield. Dark horizontal bands in the upper part, a green tint and ghost shapes are reflections of the dashboard, NOT tunnels, overpasses or bridges. There are no tunnels on this road. Roadworks and vehicles are temporary: ignore them.
Prefer the July photo for vegetation and road markings. Distances are meters ahead of the camera. barrier_from_m and barrier_to_m bound the barrier in this strip (0 to 50). retaining_wall_height_m is 0 if there is no wall. verge_width_m is from the edge of the asphalt to the first fence, wall, ditch bank or trees. tree_edge_distance_m is from the edge of the asphalt to the first tree trunks (99 if none). List only houses clearly visible within 60 m, with their distance from the road (setback). For signs, give the text exactly as written, or an empty string. landmark: a permanent thing that a local would recognize (church, monument, gas station, dam, inn, river bridge), or an empty string.'''
def b64(f):return {'inlineData':{'mimeType':'image/jpeg','data':base64.b64encode(open(D+f,'rb').read()).decode()}}
MODEL=sys.argv[1] if len(sys.argv)>1 else 'gemini-3.8-flash'
def run(v):
    d,e,f,i=v;o=f'{D}labels/{i}.json'
    if os.path.exists(o):return 0
    w=[x for x in W if abs(x[0]-d)<14 and x[3]!=i]
    parts=[b64(f)]+([b64(min(w,key=lambda x:abs(x[0]-d))[2])] if w else [])+[{'text':prompt}]
    body={'contents':[{'parts':parts}],'generationConfig':{'responseMimeType':'application/json','responseSchema':schema,'temperature':0.1}}
    for a in range(5):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent',data=json.dumps(body).encode(),headers={'x-goog-api-key':key,'Content-Type':'application/json'}),timeout=180))
            j=json.loads(''.join(p.get('text','') for p in r['candidates'][0]['content']['parts'] if not p.get('thought')));j['d']=d;j['photo']=i;open(o,'w').write(json.dumps(j));return r.get('usageMetadata',{}).get('totalTokenCount',0)
        except urllib.error.HTTPError as x:m=f'{x.code} {x.read()[:200]}'
        except Exception as x:m=str(x)[:150]
        time.sleep(5*(a+1))
    print(f,m,flush=True);return 0
os.makedirs(D+'labels',exist_ok=True)
S=V if len(sys.argv)<3 else V[::int(sys.argv[2])]
with cf.ThreadPoolExecutor(8) as ex:t=list(ex.map(run,S))
print('tokens',sum(t),'files',len(os.listdir(D+'labels')))
