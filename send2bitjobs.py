from rq import Queue
import tasks
import redis
from rq.job import Job 
import glob, sys, os
from settings import *
import numpy as np
import time
import datetime
#from alert_redis import enqueue
TIMEOUT = 360000


HOMEDIR='/data5/ZD2025_1_1/'
HOMEDIR2='/data5/ZD2025_5/*/'
#HOMEDIR3='/data5/ZD2025_1_1/'
WORKDIR='/data27/zhuww/Services/MQdispatch/'
OUTDIR='/data27/ZD2025_1_1_2bit/'


testfiles = glob.glob('/data5/*')
if len(testfiles) == 0:
    print('ls /data5/ ', testfiles)
    print('/data5 not mounted!')
    raise 

sentfiles = []
sentfiles_set = set(sentfiles)

def sendfile(filename):
    pass

def queuejobs(q, jobs):
    for job in jobs:
        q.enqueue_job(job)

def serve(HOMEDIR, pattern='', delay=0, marker={}):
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
    if existfiles.shape == ():
        existfiles = [existfiles]
    allfiles_set = set([ f[0:-5] for f in allfiles])
    #existfiles_set = set([f[1:-7] for f in existfiles])
    existfiles_set = set([f[0:-5] for f in existfiles])

    files_to_send = sorted(allfiles_set - existfiles_set - sentfiles_set)[:] #, key=sorter)
    tosendfiles = []
    print('number of files to send:', len(files_to_send))

    if delay == 0:

        sentfiles_set |= set(files_to_send)
        for f in files_to_send:
            tosendfiles.append(f +'.fits') 
        print('number of files sent from %s: %d' % (HOMEDIR, len(tosendfiles)))

    elif len(files_to_send) > 0 and delay > 0:
        last_file = files_to_send[-1] + '.fits'
        mtime = os.path.getmtime(last_file)
        mtime = datetime.datetime.strptime(time.ctime(mtime), "%a %b %d %H:%M:%S %Y")
        #now = time.time()
        now = datetime.datetime.now() 
        #(now - mtime) > datetime.timedelta(seconds=delay)
        marker[delay] = mtime
        #if not delay in marker:
            ##print 'waiting for 6 hours before compression, ', (delay - (now - marker[delay]))/3600., 'hours left.'
            ##print 'waiting for 6 hours before compression, ', (datetime.timedelta(seconds=delay) - (now - marker[delay])), ' left.'
            #print 'waiting for 6 hours before compression, ', datetime.timedelta(seconds=delay), ' left.'
        if (now - marker[delay]) > datetime.timedelta(seconds=delay):
            for f in files_to_send:
                tosendfiles.append(f +'.fits') 
            sentfiles_set |= set(files_to_send)
            print('number of files sent from %s: %d' % (HOMEDIR, len(tosendfiles)))
        else:
            #print 'waiting for 6 hours before compression, ', (delay - (now - marker[delay]))/3600., 'hours left.'
            print('number of files wating to be sent from %s: %d' % (HOMEDIR, len(tosendfiles)))
            print('waiting for 6 hours before compression, ', datetime.timedelta(seconds=delay) - (now - marker[delay]), 'time left.')
            pass

    else:
        print('delay: ', delay, ' number of files to send: ', len(files_to_send))
        try:
            del marker[delay]
        except:pass


    return tosendfiles


while True:
    #connection = pika.BlockingConnection(pika.ConnectionParameters(host='10.128.8.21'))
    #channel = connection.channel()
    #channel.queue_declare(queue='compressor', durable=True)

    my_connection = redis.Redis(REDIS_HOST, port=REDIS_PORT, password=REDIS_PASSWORD, db=REDIS_DB)
    q = Queue('default', connection=my_connection)

    filelist = []
    filelist.extend(serve(HOMEDIR, delay=21600))
    filelist.extend(serve(HOMEDIR2))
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
        #enqueue(infile)
        basename = os.path.basename(f)
        rootname = basename[:-5]
        fcomp = infile.split('/')[3:]
        fcomp[-1] = rootname
        #if not (infile.find('ZD2024_1_1')  == -1):
            #outfile = OUTDIR + '/'.join(infile.split('/')[2:])
        #else:
            #outfile = OUTDIR + '/'.join(fcomp)
        outfile = OUTDIR + '/'.join(fcomp)
        cmd = 'python /data27/zhuww/Services/MQdispatch/compresstwobit.py %s %s' % (infile, outfile)
        job = Job.create(tasks.runcommand, (WORKDIR,  [cmd]),  timeout=TIMEOUT)
        jobs.append(job)
    queuejobs(q, jobs)

    #del connection, channel
    time.sleep(300)

#connection.close()
