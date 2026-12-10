import sys, json, csv, os, numpy as np, cv2
sys.path.insert(0,'eval')
import turnout_study as T
T.setup('solution_v23')
P,C=T.P,T.C
def draw(kind, key, out, prior_frames=0):
    if kind=='HR':
        geo=json.load(open('eval/out/cue_refit_geometry.json')); f=geo['f_px']
        e=[x for x in json.load(open('eval/labels/turnout_HR.json'))['labels'] if x['idx']==key][0]
        g=geo['scenarios'][e['scenario']]; h=g['h']
        T.set_geom(F_PX=f,F_TIMES_H=f*h,F_FOOT=f*(h+0.09),CAM_H=h,V_H=g['v_h'],U_VP=g['u_vp'])
        RG=T.MAIN+'/eval/external/railgoerl24/'
        lab=T.read_png(RG+'seg/labels/'+e['stem']+'.png'); rail=T.read_png(RG+'seg/rail/'+e['stem']+'.png'); img=cv2.imread(RG+'frames/'+e['stem']+'.jpg')
        tr=C.OwnTrack(); P.OT_ENABLE=True; v=C.FrameView(lab,rail,P.V_H,tr)
    else:
        fr=list(csv.DictReader(open('frames.csv')))
        T.set_geom(); tr=C.OwnTrack(); P.OT_ENABLE=True
        for i in range(max(0,key-prior_frames),key+1):
            stem=f"{int(fr[i]['index']):04d}_{fr[i]['time_ms']}"
            lab=T.read_png(T.MAIN+'/tools/rails/seg_m2f/labels/'+stem+'.png'); rail=T.read_png(T.MAIN+'/tools/rails/seg_m2f/rail/'+stem+'.png')
            v=C.FrameView(lab,rail,P.V_H,tr)
        img=cv2.imread(T.MAIN+'/'+fr[key]['file'])
    ov=img.copy(); rm=rail>=128; ov[rm]=(0.6*ov[rm]+0.4*np.array([0,0,255])).astype(np.uint8)
    for r in range(v.H):
        if v._uhat is not None and r>P.V_H+2: cv2.circle(ov,(int(v._uhat[r]),r),1,(255,255,0),-1)
        if np.isfinite(v.centre[r]): cv2.circle(ov,(int(v.centre[r]),r),1,(0,255,0),-1)
        if v.turnout_row[r]: cv2.circle(ov,(5,r),2,(0,255,255),-1)
    print(kind,key,'zones',v.turnout_zones,'top',v.top_row)
    cv2.imwrite(out,ov)
if __name__=='__main__':
    draw(sys.argv[1],int(sys.argv[2]),sys.argv[3],int(sys.argv[4]) if len(sys.argv)>4 else 0)
