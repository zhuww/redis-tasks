from rq import Queue
import tasks
import redis
from rq.job import Job 
import glob, sys, os
from settings import *
import numpy as np
import time
TIMEOUT = 360000


HOMEDIR='/data5/ZD2025_1_1/'
WORKDIR='/data27/zhuww/Services/MQdispatch/'
OUTDIR='/data27/ZD2025_1_1_2bit/'

sentfiles = []
sentfiles_set = set(sentfiles)

def sendfile(filename):
    pass

def queuejobs(q, jobs):
    for job in jobs:
        q.enqueue_job(job)

def serve(HOMEDIR, pattern=''):
    global sentfiles, sentfiles_set
    #os.chdir(HOMEDIR)
    if pattern == '':
        allfiles = glob.glob(HOMEDIR+'*/*.fits') + glob.glob(HOMEDIR+'*/*/*.fits') + glob.glob(HOMEDIR+'*/*/*/*.fits')
    #elif pattern == 'P':
        #allfiles = glob.glob(HOMEDIR+'M31_P??_??/*/*.fits') + glob.glob(HOMEDIR+'M31_P??_??/*/*/*.fits')
    else:
        allfiles = glob.glob(HOMEDIR+'*/*/*%s*.fits' % pattern) + glob.glob(HOMEDIR+'*/*/*/*%s*.fits' % pattern)

    print('discovered %d new files in dir %s' % (len(allfiles), HOMEDIR))
    #os.chdir(DSTDIR)
    #existfiles = glob.glob('./*/*/*.fil') + glob.glob('./*/*/*/*.fil')
    existfiles = np.genfromtxt(WORKDIR+'twobitfiles.txt', dtype='|S200')
    allfiles_set = set([ f[0:-5] for f in allfiles])
    #existfiles_set = set([f[1:-7] for f in existfiles])
    existfiles_set = set([f[0:-5] for f in existfiles])

    files_to_send = sorted(allfiles_set - existfiles_set - sentfiles_set)[:100] #, key=sorter)
    sentfiles_set |= set(files_to_send)

    #print 'number of files to send: ', len(files_to_send)
    tosendfiles = []
    for f in files_to_send:
        tosendfiles.append(f +'.fits') 
    print('number of files sent from %s: %d' % (HOMEDIR, len(tosendfiles)))
    return tosendfiles


#while True:
if __name__ == '__main__':
    #connection = pika.BlockingConnection(pika.ConnectionParameters(host='10.128.8.21'))
    #channel = connection.channel()
    #channel.queue_declare(queue='compressor', durable=True)

    my_connection = redis.Redis(REDIS_HOST, port=REDIS_PORT, password=REDIS_PASSWORD, db=REDIS_DB)
    q = Queue('default', connection=my_connection)

    filelist = sys.argv[1:]
    #filelist.extend(serve(HOMEDIR))
    #serve(HOMEDIR2)
    #serve(HOMEDIR3)
    #serve(HOMEDIR4)
    #serve(HOMEDIR5)
    #serve(HOMEDIR6)
    #serve(HOMEDIR7)
    #serve(HOMEDIR8)
    #serve(HOMEDIR9)

    jobs = []
    for f in filelist:
        infile = f
        basename = os.path.basename(f)
        rootname = basename[:-5]
        fcomp = infile.split('/')[3:]
        fcomp[-1] = rootname
        outfile = OUTDIR + '/'.join(fcomp)
        cmd = 'python /data27/zhuww/Services/MQdispatch/compresstwobit.py %s %s' % (infile, outfile)
        job = Job.create(tasks.runcommand, (WORKDIR,  [cmd]),  timeout=TIMEOUT)
        jobs.append(job)
    queuejobs(q, jobs)

    #del connection, channel
    time.sleep(10)

#connection.close()
