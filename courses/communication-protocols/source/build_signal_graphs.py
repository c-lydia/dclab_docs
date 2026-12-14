"""Reproducible teaching graphs; idealized signals, not hardware captures.

CAN nominal levels follow TI SLOA101B, Figure 7. The equal-noise example
illustrates subtraction within a receiver's valid common-mode range.
"""
import os
os.environ.setdefault('MPLCONFIGDIR','/tmp/course-graph-matplotlib')
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT=Path(__file__).resolve().parents[1]/'figures'
BG='#F5F8FF'; BLUE='#0C0A9E'; CYAN='#187F93'; PINK='#B04572'; INK='#21283C'; GRID='#D9E0ED'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':13,'axes.titlesize':16,
 'axes.labelsize':13,'axes.edgecolor':GRID,'axes.labelcolor':INK,'text.color':INK,
 'xtick.color':INK,'ytick.color':INK,'figure.facecolor':BG,'axes.facecolor':BG,
 'savefig.facecolor':BG,'svg.fonttype':'none'})

def base(rows=2,height=6.1):
 fig,axes=plt.subplots(rows,1,figsize=(14,height),sharex=True,squeeze=False)
 axes=axes[:,0]
 fig.subplots_adjust(left=.09,right=.97,top=.84,bottom=.15,hspace=.33)
 for ax in axes:
  ax.spines[['top','right']].set_visible(False)
  ax.grid(axis='y',color=GRID,linewidth=.7)
 return fig,axes

def save(fig,name,footer):
 footnote=fig.text(.09,.035,footer,fontsize=10.5,color=INK)
 for suffix in ('png','svg','pdf'):
  fig.savefig(OUT/(name+'.'+suffix),dpi=180)
 # Slides already supply a title and caption. Use the space for larger traces
 # and labels; the complete explanatory figure remains in the handout.
 footnote.set_visible(False)
 fig._suptitle.set_visible(False)
 fig.set_size_inches(14,4.8)
 fig.subplots_adjust(left=.11,top=.94,bottom=.15,hspace=.45)
 for ax in fig.axes:
  ax.tick_params(labelsize=14)
  ax.xaxis.label.set_fontsize(15)
  ax.yaxis.label.set_fontsize(15)
  for label in ax.texts:label.set_fontsize(max(label.get_fontsize(),15))
  legend=ax.get_legend()
  if legend:
   for label in legend.get_texts():label.set_fontsize(14)
 if name.startswith('can_'):
  fig.axes[0].set_ylabel('Bus voltage\n(V)')
  fig.axes[1].set_ylabel('Differential\nvoltage (V)')
  for label in fig.axes[1].texts:
   if label.get_text().startswith('Recessive'):
    label.set_position((.12,.2));label.set_fontsize(14)
 if name=='uart_throughput':fig.axes[0].set_ylabel('Payload throughput (B/s)')
 fig.savefig(OUT/(name+'_slide.png'),dpi=180)
 plt.close(fig)

def logic(ax,label):
 ax.set_ylim(-.3,1.65);ax.set_yticks([0,1],['LOW','HIGH']);ax.set_ylabel(label,rotation=0,labelpad=25)

# CAN: 500 kbit/s gives 2 microseconds per bit. Sequence is illustrative only.
t=np.linspace(0,12,6001)
bits=np.array([1,0,0,1,0,1]);index=np.minimum((t/2).astype(int),5)
dominant=1-bits[index]
h=2.5+dominant;l=2.5-dominant;diff=h-l
assert np.allclose(diff,2*dominant)
fig,(a,b)=base()
fig.suptitle('CAN: the receiver uses CANH − CANL',x=.09,ha='left',fontsize=19)
a.plot(t,h,color=BLUE,lw=2.8,label='CANH');a.plot(t,l,color=PINK,lw=2.8,ls='--',label='CANL')
a.set_ylim(1.05,4.25);a.set_yticks([1.5,2.5,3.5]);a.set_ylabel('Bus voltage\n(V to reference)')
a.legend(loc='upper right',ncol=2,frameon=False)
for i,bit in enumerate(bits):
 a.text(i*2+1,3.95,'R = 1' if bit else 'D = 0',ha='center',fontsize=12,color=CYAN)
 if not bit:
  a.axvspan(i*2,(i+1)*2,color=CYAN,alpha=.055);b.axvspan(i*2,(i+1)*2,color=CYAN,alpha=.055)
b.plot(t,diff,color=CYAN,lw=3);b.set_ylim(-.35,2.65);b.set_yticks([0,2]);b.set_ylabel('Difference\nCANH − CANL (V)')
b.text(.6,.2,'Recessive: ≈ 0 V',fontsize=12);b.text(2.45,2.2,'Dominant: ≈ 2 V',fontsize=12)
b.set_xlim(0,12);b.set_xticks(np.arange(0,13,2));b.set_xlabel('Time (µs) — illustrative bits at 500 kbit/s')
save(fig,'can_differential_levels','Illustrative nominal high-speed CAN levels, not an ESP32 GPIO waveform. Actual bus levels depend on the transceiver.')

noise=.6*np.exp(-((t-4.2)/.45)**2)
noisy_h=h+noise;noisy_l=l+noise
assert np.allclose(noisy_h-noisy_l,diff)
fig,(a,b)=base()
fig.suptitle('CAN: equal noise on both wires cancels in the difference',x=.09,ha='left',fontsize=18)
a.plot(t,noisy_h,color=BLUE,lw=2.8,label='CANH + noise');a.plot(t,noisy_l,color=PINK,lw=2.8,ls='--',label='CANL + noise')
a.set_ylim(1.1,4.9);a.set_yticks([1.5,2.5,3.5,4.1]);a.set_ylabel('Bus voltage\n(V to reference)')
a.legend(loc='upper right',ncol=2,frameon=False)
a.annotate('+0.6 V on both wires',xy=(4.2,4.1),xytext=(.5,4.5),fontsize=12,arrowprops={'arrowstyle':'->','color':INK})
a.annotate('',xy=(4.2,2.1),xytext=(3.5,3.0),arrowprops={'arrowstyle':'->','color':INK})
b.plot(t,noisy_h-noisy_l,color=CYAN,lw=3);b.set_ylim(-.35,2.9);b.set_yticks([0,2]);b.set_ylabel('Difference\nCANH − CANL (V)')
b.text(2.5,2.35,'(3.5 + 0.6) − (1.5 + 0.6) = 2.0 V',fontsize=13,color=BLUE)
b.set_xlim(0,12);b.set_xticks(np.arange(0,13,2));b.set_xlabel('Time (µs) — the data difference is unchanged')
save(fig,'can_common_mode_noise','Ideal equal coupling. Real rejection is limited: unequal noise remains, and the receiver must stay within its common-mode range.')

# I2C: START, address 0x68 + write bit, target ACK, STOP.
u=np.linspace(0,11.6,11601);clock=np.ones_like(u);data=np.ones_like(u)
data[(u>=.5)&(u<11)]=0
address_bits=[1,1,0,1,0,0,0,0,0]
for j,bit in enumerate(address_bits):
 start=1+j
 clock[(u>=start)&(u<start+.5)]=0
 data[(u>=start+.05)&(u<start+1.05)]=bit
clock[(u>=10)&(u<10.5)]=0
data[(u>=11)]=1
for j,bit in enumerate(address_bits):assert data[np.argmin(abs(u-(1.75+j)))]==bit
fig,(a,b)=base()
fig.suptitle('I2C: START → address + write bit → ACK → STOP',x=.09,ha='left',fontsize=18)
a.plot(u,clock,color=BLUE,lw=2.3);logic(a,'SCL')
b.plot(u,data,color=CYAN,lw=2.5);logic(b,'SDA')
labels=['A6','A5','A4','A3','A2','A1','A0','W','ACK']
for j,(label,bit) in enumerate(zip(labels,address_bits)):
 a.text(j+1.65,1.25,label,ha='center',fontsize=12,color=PINK if j==8 else INK)
 b.text(j+1.65,1.25,str(bit),ha='center',fontsize=13)
for ax in (a,b):
 ax.axvspan(9,10,color=PINK,alpha=.09);ax.axvline(.5,color=PINK,lw=1,ls=':');ax.axvline(11,color=PINK,lw=1,ls=':')
b.annotate('START',xy=(.5,.5),xytext=(.0,-.25),fontsize=11,color=PINK)
b.annotate('STOP',xy=(11,.5),xytext=(10.55,-.25),fontsize=11,color=PINK)
b.set_xlim(0,11.6);b.set_xticks([]);b.set_xlabel('Time →    address bits 1101000 = 0x68; W = 0; target ACK = 0')
save(fig,'i2c_address_timing','Timing illustration, not to scale. START/STOP change SDA while SCL is HIGH; ordinary data changes while SCL is LOW.')

# SPI mode 0: rising-edge samples; falling-edge data changes.
u=np.linspace(0,10,10001);cs=np.ones_like(u);cs[(u>=.5)&(u<9)]=0
clock=np.zeros_like(u);mosi=np.zeros_like(u);miso=np.zeros_like(u)
sent=[int(x) for x in f'{0xA5:08b}'];received=[int(x) for x in f'{0x3C:08b}']
for j,(outbit,inbit) in enumerate(zip(sent,received)):
 sample=1+j
 clock[(u>=sample)&(u<sample+.5)]=1
 start=.5+j
 mosi[(u>=start)&(u<start+1)]=outbit
 miso[(u>=start)&(u<start+1)]=inbit
for j in range(8):
 assert mosi[np.argmin(abs(u-(1.1+j)))]==sent[j]
 assert miso[np.argmin(abs(u-(1.1+j)))]==received[j]
fig,axes=base(4,7.0);fig.subplots_adjust(hspace=.2,top=.87,bottom=.13)
fig.suptitle('SPI mode 0: sample on rising edges, shift on falling edges',x=.09,ha='left',fontsize=18)
for ax,name,values,color in zip(axes,['CS','SCK','MOSI','MISO'],[cs,clock,mosi,miso],[INK,BLUE,CYAN,PINK]):
 ax.plot(u,values,color=color,lw=2.2);logic(ax,name)
 for sample in range(1,9):ax.axvline(sample,color=BLUE,ls=':',lw=.8,alpha=.4)
for ax,values,bits_ in [(axes[2],mosi,sent),(axes[3],miso,received)]:
 for j,bit in enumerate(bits_):
  ax.plot(1+j,bit,'o',color=BLUE,markersize=4)
  ax.text(1+j,1.25,str(bit),ha='center',fontsize=12)
axes[-1].set_xlim(0,10);axes[-1].set_xticks([])
axes[-1].set_xlabel('Time →    MOSI: 0xA5    MISO: 0x3C    MSB first; eight clocks while CS is LOW')
save(fig,'spi_mode0_timing','Illustrative full-duplex transfer. MISO data here comes from an example peripheral; it is not the loopback sketch’s returned byte.')

fig,ax=plt.subplots(figsize=(14,5.8));fig.subplots_adjust(left=.10,right=.95,top=.83,bottom=.20)
rate=np.linspace(0,120,241);demand=120*rate
ax.plot(rate,demand,color=BLUE,lw=3,label='120-byte line × update rate')
ax.axhline(11520,color=PINK,lw=2,ls='--',label='115200 baud / 10 = 11520 B/s')
ax.fill_between(rate,11520,demand,where=demand>11520,color=PINK,alpha=.12)
ax.scatter([10,100],[1200,12000],color=CYAN,s=60,zorder=5)
ax.annotate('10 Hz: 1200 B/s',xy=(10,1200),xytext=(18,4500),arrowprops={'arrowstyle':'->','color':CYAN},fontsize=14)
ax.annotate('100 Hz: 12000 B/s\nexceeds link capacity',xy=(100,12000),xytext=(51,9900),arrowprops={'arrowstyle':'->','color':CYAN},fontsize=14)
ax.set(xlim=(0,120),ylim=(0,15000),xlabel='Telemetry update rate (Hz)',ylabel='Required payload throughput (bytes/s)')
ax.spines[['top','right']].set_visible(False);ax.grid(color=GRID,lw=.7);ax.legend(loc='upper left',frameon=False,fontsize=12)
fig.suptitle('UART: increasing the print rate consumes the link budget',x=.10,ha='left',fontsize=18)
save(fig,'uart_throughput','8-N-1 at 115200 baud; ideal sustained capacity in one direction. Software overhead and other traffic reduce the available budget.')

fig,ax=plt.subplots(figsize=(14,5.8));fig.subplots_adjust(left=.10,right=.96,top=.82,bottom=.21)
frames=np.arange(33);pcm=np.where(frames%16<8,1000,-1000);time_ms=frames/16
ax.step(time_ms,pcm,where='post',color=BLUE,lw=2.7);ax.scatter(time_ms,pcm,color=CYAN,s=28,zorder=3)
ax.annotate('',xy=(1,1450),xytext=(0,1450),arrowprops={'arrowstyle':'<->','color':PINK,'lw':1.6})
ax.text(.5,1560,'16 frames = 1 ms = one 1 kHz period',ha='center',fontsize=13,color=PINK)
ax.text(.09,600,'8 frames\n+1000',color=BLUE,fontsize=14);ax.text(.59,-500,'8 frames\n−1000',color=BLUE,fontsize=14)
ax.set(xlim=(-.03,2.03),ylim=(-1400,1950),yticks=[-1000,0,1000],xlabel='Time (ms) — one stereo frame every 62.5 µs',ylabel='Signed 16-bit PCM sample value')
ax.spines[['top','right']].set_visible(False);ax.grid(color=GRID,lw=.7)
fig.suptitle('I2S: sample rate and audio frequency are different',x=.10,ha='left',fontsize=18)
save(fig,'i2s_pcm_samples','Decoded test samples, not the SD pin voltage. Left and right contain this same sequence: 16000 frames/s, two 16-bit slots per frame.')
print('Created six graphs as PNG, SVG and PDF.')
