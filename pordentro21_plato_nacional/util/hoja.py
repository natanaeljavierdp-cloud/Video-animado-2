import sys;from PIL import Image
fs=sys.argv[2:];w,h=300,533;C=8;o=Image.new('RGB',(w*C,h*(-(-len(fs)//C))))
for i,f in enumerate(fs): o.paste(Image.open(f).resize((w,h),Image.LANCZOS),(i%C*w,i//C*h))
o.save(sys.argv[1],quality=80)
