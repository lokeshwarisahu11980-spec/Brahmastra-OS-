"""Local CSV sampler for a dedicated Aether test VM. No process names or user data."""
import argparse
import csv
import sys
import time
from pathlib import Path
import psutil

def sample():
    memory=psutil.virtual_memory()
    swap=psutil.swap_memory()
    return [round(time.monotonic()-start,2),psutil.cpu_percent(None),
            round((memory.total-memory.available)/1048576,1),
            round(swap.used/1048576,1),swap.sin,swap.sout,len(psutil.pids())]

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--duration',type=int,default=300)
    parser.add_argument('--interval',type=int,default=5)
    args=parser.parse_args()
    if not 1<=args.interval<=args.duration:
        parser.error('Choose an interval from one second through the test duration.')
    if not Path('/etc/aether-release').exists():
        parser.error('Measure in the isolated guest. Container counters can reflect the host.')
    writer=csv.writer(sys.stdout)
    writer.writerow(['elapsed_s','cpu_pct','unavailable_mib','swap_mib','swap_in_bytes','swap_out_bytes','processes'])
    psutil.cpu_percent(None)
    start=time.monotonic()
    for t in range(args.interval,args.duration+1,args.interval):
        time.sleep(max(0,start+t-time.monotonic()))
        writer.writerow(sample())
        sys.stdout.flush()
