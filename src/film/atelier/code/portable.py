"""A self-contained, relocatable screening folder for the planner. No working or preview files."""
from pathlib import Path
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED, ZipInfo
import shutil,json,hashlib
from verify_output import OUT,check,proof,choices,digest,validate_pages,MASTER,base
package=base/'良辰_离线影集.zip'
leaf='良辰_婚礼影集/'
quick='请先读我.txt'
note="""良辰　/　香槟色婚礼

请先解压整个文件夹。用电脑上的浏览器打开「良辰_观影与布景.html」，可按镜头浏览影片，
从平面图选择入席位置，或放大并保存 4K 布景图。
点「查看入席运镜」可以边看片边看摄影机的位置和方向。
打开布景大图后，点一下即可放大，拖动可看细节。手机支持双指缩放。点「全图」返回。
图集编号和「4K布景」里的文件名一致。点「播放对应镜头」可从该机位播放。
在「良辰_布光对照.html」中，可拖动分界线比较明窗迎宾、香槟仪式与暖烛晚宴。
不需要联网或安装 Blender。

手机看布景时，可直接转发以下两张长图。
「良辰_三处布景.jpg」展示留影区、T 台和签到区。
「良辰_主舞台三种布光.jpg」展示同一机位的三种灯光效果。

在手机或电视上，只需播放「良辰_婚礼穿越_1080p.mp4」。
全片 60 秒，24 帧/秒。第 15 到 36 秒，从签到区穿过宴会厅大门，连续拍到主舞台。

本片为依据场地照片重建的三维设计预演。窗外景色及照明为设计效果。
T 台按 2 × 10 米布置，留影区按宽 5 米、深 3 米布置。厅内暂按 14 桌、每桌 10 人。
门位、桌距、净高和行进路线需要与酒店及婚礼团队实地核对。

配乐《良辰》　钢琴与弦乐
"""
def create():
    raw=json.loads((proof/'release.json').read_text())
    pages=validate_pages()
    names=['良辰_观影与布景.html',MASTER.name,'良辰_穿越动线.jpg','良辰_布光对照.html',
           '良辰_画面预览.jpg','良辰_三处布景.jpg','良辰_主舞台三种布光.jpg']+[f'4K布景/{name}.jpg' for name in sorted(choices.values())]
    assert len(names)==len(set(names))==17
    # The gallery has the camera overlay on its main player. The separate editor's
    # 21-second page lives beside its own MP4 and is not part of the portable set.
    included={q for q in names if q.endswith('.html')}
    assert included=={'良辰_观影与布景.html','良辰_布光对照.html'}
    for page in included:
        missing=set(pages[page]).difference(names)
        assert not missing,(page,sorted(missing))
    amount=0
    for name in names:
        p=OUT/name
        assert not p.is_symlink() and p.is_file()
        assert digest(p)==raw['files'][name]['sha256']
        amount+=p.stat().st_size
    assert shutil.disk_usage(base).free>amount+3_500_000_000
    tmp=package.with_suffix('.work.zip')
    with ZipFile(tmp,'w') as z:
        z.writestr(leaf+quick,note.replace('\n','\r\n').encode('utf-8-sig'),compress_type=ZIP_DEFLATED)
        for name in names:
            z.write(OUT/name,leaf+name,compress_type=ZIP_DEFLATED if name.endswith('.html') else ZIP_STORED)
    with ZipFile(tmp) as z:
        assert z.testzip() is None
        assert z.namelist()==[leaf+n for n in [quick]+names]
        for name in names:
            with z.open(leaf+name) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==raw['files'][name]['sha256']
        assert z.read(leaf+quick).decode('utf-8-sig').replace('\r\n','\n')==note
    tmp.replace(package)
    result={'archive':package.name,'bytes':package.stat().st_size,'sha256':digest(package),'folder':leaf,'files':[quick]+names}
    (proof/'portable.json').write_text(json.dumps(result,ensure_ascii=False,indent=1))
    print('CHECKED SHARE ARCHIVE',package,result['bytes'],len(result['files']))
if __name__=='__main__':create()
