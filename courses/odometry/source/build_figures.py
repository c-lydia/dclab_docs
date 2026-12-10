"""Rebuild vector diagrams and illustrative plots for the odometry lesson."""
from pathlib import Path
import os
os.environ.setdefault('MPLCONFIGDIR', '/tmp/odometry-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Circle, Arc
import numpy as np

OUT = Path(__file__).resolve().parents[1] / 'figures'
BG, BLUE, TEAL, PINK, INK, GRAY = '#F5F8FF', '#0C0A9E', '#187F93', '#B43177', '#21283C', '#57627B'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 13,
    'text.color': INK, 'axes.labelcolor': INK, 'axes.facecolor': BG,
    'figure.facecolor': BG, 'axes.spines.top': False, 'axes.spines.right': False,
    'svg.fonttype': 'none', 'pdf.fonttype': 42, 'lines.linewidth': 2.5})


def save(fig, name, caption):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.text(.5, .025, caption, ha='center', fontsize=10, color=GRAY)
    for ext in ('svg', 'png', 'pdf'):
        fig.savefig(OUT / f'{name}.{ext}', dpi=180)
    plt.close(fig)


def arrow(ax, a, b, color=TEAL, **kw):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-|>', mutation_scale=18,
                               linewidth=2, color=color, **kw))


def canvas():
    fig, ax = plt.subplots(figsize=(14, 5.6))
    fig.subplots_adjust(left=.025, right=.975, top=.96, bottom=.12)
    ax.set(xlim=(0, 14), ylim=(0, 5))
    ax.axis('off')
    return fig, ax


def box(ax, x, y, w, h, title, detail='', color=BLUE):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.08',
                               facecolor='white', edgecolor=color, linewidth=1.8))
    ax.text(x+w/2, y+h*.7 if detail else y+h/2, title, ha='center', va='center',
            fontsize=15, weight='bold', color=color)
    if detail:
        ax.text(x+w/2, y+h*.29, detail, ha='center', va='center', fontsize=11)


def coordinate_frames():
    fig, ax = canvas()
    origin = np.array([1., .7]); body = np.array([4.2, 2.1]); yaw = np.pi/6
    ax.plot(*body, 'o', color=INK)
    arrow(ax, origin, (6.9, .7), BLUE); arrow(ax, origin, (1., 4.7), BLUE)
    ax.text(6.8,.35, r'$x^o$', color=BLUE, fontsize=18)
    ax.text(.55,4.55, r'$y^o$', color=BLUE, fontsize=18)
    ax.text(.6,.25,'odom', color=BLUE)
    ax.plot([body[0],body[0],origin[0]], [.7,body[1],body[1]], '--', color=GRAY, lw=1)
    ax.text(2.6,.38, r'$x^o$', color=GRAY); ax.text(.5,1.6,r'$y^o$',color=GRAY)
    ax.add_patch(Circle(body,.58,facecolor='#E4EAF8',edgecolor=TEAL))
    for v, label in [(np.array([np.cos(yaw),np.sin(yaw)]),'$x^b$ / forward'),
                     (np.array([-np.sin(yaw),np.cos(yaw)]),'$y^b$ / left')]:
        end=body+v*2
        arrow(ax,body,end,TEAL)
        ax.text(end[0]-.15,end[1]+.25,label,color=TEAL,fontsize=14)
    ax.plot([body[0],body[0]+1.7],[body[1],body[1]],':',color=GRAY)
    ax.add_patch(Arc(body,2.4,2.4,theta1=0,theta2=30,color=PINK,lw=2))
    ax.text(5.5,2.35,r'$\psi$',color=PINK,fontsize=20)
    ax.text(3.6,1.15,'base_link',color=TEAL)
    ax.text(8,4.15,'ROTATE A VELOCITY',fontsize=16,color=BLUE,weight='bold')
    ax.text(8,3.35,r'$v^o = R(\psi)\,v^b$',fontsize=24)
    ax.text(8,2.45,'Forward at yaw +90°\nbecomes positive odom y.',fontsize=17)
    ax.text(8,1.1,'Points also need translation.\nVelocity at this origin does not.',fontsize=14,color=GRAY)
    save(fig,'coordinate_frames','TOP VIEW  /  +z points out of the page; positive yaw is counterclockwise; schematic pose')


def midpoint_path():
    fig, axes = plt.subplots(1,2,figsize=(14,5.6))
    fig.subplots_adjust(left=.07,right=.98,bottom=.19,top=.86,wspace=.3)
    v,w,dt,T=.5,1.,.2,2.
    times=np.arange(0,T+dt/2,dt)
    exact=np.column_stack((v/w*np.sin(times*w),v/w*(1-np.cos(times*w))))
    paths=[]
    for offset in (0,.5):
        heading=(times[:-1]+offset*dt)*w
        paths.append(np.vstack(([0.,0.],np.cumsum(v*dt*np.column_stack((np.cos(heading),np.sin(heading))),axis=0))))
    fine=np.linspace(0,T,400)
    ax=axes[0]; ax.plot(v/w*np.sin(fine),v/w*(1-np.cos(fine)),color=INK,label='Exact arc')
    for path,label,color in zip(paths,['Euler','Midpoint'],[PINK,TEAL]):
        ax.plot(path[:,0],path[:,1],'o--',color=color,label=label,ms=4)
    ax.set(xlabel='odom x (m)',ylabel='odom y (m)',title='Heading choice changes the path',aspect='equal')
    ax.legend(fontsize=11); ax.grid(alpha=.2)
    for path,label,color in zip(paths,['Euler error','Midpoint error'],[PINK,TEAL]):
        axes[1].plot(times,np.linalg.norm(path-exact,axis=1)*1000,'o-',label=label,color=color,ms=4)
    axes[1].set(xlabel='Time (s)',ylabel='Position error (mm)',title='Compare against the analytic circle')
    axes[1].legend(fontsize=11); axes[1].grid(alpha=.2)
    save(fig,'midpoint_path','SYNTHETIC  /  v = 0.5 m/s, yaw rate = 1 rad/s; exaggerated 0.20 s step (node: 0.02 s); no slip')


def yaw_unwrap():
    fig, axes=plt.subplots(1,2,figsize=(14,5.6))
    fig.subplots_adjust(left=.07,right=.98,bottom=.19,top=.85,wspace=.3)
    t=np.linspace(0,8,161); continuous=t*90; wrapped=(continuous+180)%360-180
    for data,label,color in [(continuous,'Accumulated yaw',TEAL),(wrapped,'Quaternion → atan2 yaw',PINK)]:
        axes[0].plot(t,data,label=label,color=color)
    axes[0].set(xlabel='Time (s)',ylabel='Yaw (degrees)',title='Two complete counterclockwise turns')
    axes[0].legend(fontsize=10); axes[0].grid(alpha=.2)
    degrees=np.array([177,179,-179,-177]); fixed=np.array([177,179,181,183])
    axes[1].plot(range(4),fixed,'o-',color=TEAL)
    for i,d in enumerate(degrees):
        axes[1].annotate(f'raw {d:+d}°',(i,fixed[i]),xytext=(0,13),textcoords='offset points',ha='center',fontsize=12,color=PINK)
    axes[1].set(xticks=range(4),xticklabels=['k−1','k','k+1','k+2'],xlim=(-.4,3.4),ylim=(175,185),
                xlabel='Consecutive valid samples',ylabel='Continuous yaw (degrees)',title='The boundary crossing is only +2°')
    axes[1].grid(alpha=.2)
    save(fig,'yaw_unwrap','SYNTHETIC  /  Zero-degree startup; shortest-difference unwrapping requires less than 180° per valid sample')


def sensor_flow():
    fig,ax=canvas()
    box(ax,.2,3.1,3.1,1.35,'Four wheel encoders','/encoder_feedback\ncan_id + speed',TEAL)
    box(ax,.2,.5,3.1,1.35,'HFI-A9 orientation','/imu/data_raw\nnormalized quaternion',PINK)
    box(ax,4.1,3.1,3.3,1.35,'Forward kinematics','wheel rad/s → body vx, vy',TEAL)
    box(ax,4.1,.5,3.3,1.35,'Yaw extraction','startup zero + unwrap',PINK)
    box(ax,8.2,1.8,2.4,1.4,'Pose update','freshness gate\nmidpoint integration')
    box(ax,11.4,3.1,2.35,1.35,'/odom','pose + body twist')
    box(ax,11.4,.5,2.35,1.35,'/tf','odom → base_link')
    arrow(ax,(3.4,3.8),(4,3.8),TEAL);arrow(ax,(3.4,1.2),(4,1.2),PINK)
    arrow(ax,(7.5,3.8),(8.1,2.8),TEAL);arrow(ax,(7.5,1.2),(8.1,2.2),PINK)
    arrow(ax,(10.7,2.8),(11.3,3.8));arrow(ax,(10.7,2.2),(11.3,1.2))
    save(fig,'sensor_flow','DATA FLOW  /  Latest received values; all five sensors must be valid and fresh; odom and TF share a timestamp')


def tf_tree():
    fig,ax=canvas()
    for x,title,detail in [(.2,'map','global reference'),(4.6,'odom','continuous local reference'),(9.5,'base_link','robot chassis')]:
        box(ax,x,3.3,3,1.15,title,detail)
    arrow(ax,(3.3,3.87),(4.5,3.87),GRAY,linestyle='--')
    ax.text(3.9,4.75,'SLAM / AMCL',ha='center',fontsize=11,color=GRAY)
    arrow(ax,(7.7,3.87),(9.4,3.87),TEAL)
    ax.text(8.55,4.75,'odometry_node',ha='center',fontsize=12,color=TEAL)
    ax.text(8.55,2.9,'dynamic /tf',ha='center',fontsize=11,color=TEAL)
    box(ax,7.4,.3,2.6,1.1,'imu_link','fixed sensor mount',PINK)
    box(ax,11,.3,2.6,1.1,'laser_frame','optional sensor',PINK)
    arrow(ax,(10.5,3.2),(8.7,1.5),PINK);arrow(ax,(11.5,3.2),(12.3,1.5),PINK)
    ax.text(.25,2.1,'One parent per frame. No loops.',fontsize=17,color=BLUE)
    ax.text(.25,1.1,'This node owns odom → base_link.\nDisable its TF if an EKF owns that edge.',fontsize=13)
    save(fig,'tf_tree','TF OWNERSHIP  /  map → odom is external; sensor mounts use /tf_static; driver orientation is already labeled base_link')


def feedback_timeline():
    fig,(ax,pose)=plt.subplots(2,1,figsize=(14,5.6),sharex=True,
                              gridspec_kw={'height_ratios':[1.2,1]})
    fig.subplots_adjust(left=.16,right=.97,bottom=.2,top=.86,hspace=.35)
    ax.set(xlim=(0,1.05),ylim=(.5,3),yticks=[1.1,2.3],
           yticklabels=['Output updates','Sensor status'],title='A feedback gap must not become a large integration step')
    ax.broken_barh([(0,.5),(.8,.25)],(2.1,.4),facecolors=TEAL)
    ax.broken_barh([(.5,.3)],(2.1,.4),facecolors=PINK)
    ax.text(.15,2.7,'FRESH',ha='center',color=TEAL)
    ax.text(.65,2.7,'STALE',ha='center',color=PINK)
    ax.text(.91,2.7,'FRESH',ha='center',color=TEAL)
    normal=np.r_[np.arange(.02,.5,.02),np.arange(.82,1.05,.02)]
    ax.plot(normal,np.full_like(normal,1.1),'|',color=TEAL,ms=16)
    ax.plot([0,.8],[1.1,1.1],'o',color=BLUE,ms=7)
    ax.axvline(.3,color=GRAY,ls=':',lw=1)
    ax.annotate('last IMU receipt',xy=(.3,2.1),xytext=(.14,1.7),fontsize=10,
                arrowprops={'arrowstyle':'->','color':GRAY})
    ax.annotate('timeout',xy=(.5,2.1),xytext=(.5,1.55),fontsize=10,
                arrowprops={'arrowstyle':'->','color':GRAY})
    t=np.arange(0,1.051,.01); x=.4*np.minimum(t,.48)+.4*np.maximum(t-.8,0)
    pose.plot(t,x,color=BLUE)
    pose.axvspan(.5,.8,color=PINK,alpha=.08)
    pose.set(xlabel='Time (s)',ylabel='Pose x (m)',ylim=(0,.35))
    pose.annotate('Held pose: motion unknown',xy=(.64,.192),xytext=(.38,.30),fontsize=11,
                  arrowprops={'arrowstyle':'->','color':GRAY})
    pose.annotate('Recovery: dt = 0',xy=(.8,.192),xytext=(.79,.04),fontsize=11,
                  arrowprops={'arrowstyle':'->','color':GRAY})
    for panel in (ax,pose): panel.grid(axis='x',alpha=.2)
    save(fig,'feedback_timeline','ILLUSTRATIVE  /  50 Hz timer, vx = 0.4 m/s; 0.20 s receipt timeout; first recovered update establishes a baseline')


if __name__ == '__main__':
    for draw in (coordinate_frames, midpoint_path, yaw_unwrap, sensor_flow, tf_tree, feedback_timeline):
        draw()
    print(f'Wrote six figures (SVG, PNG, PDF) to {OUT}')
