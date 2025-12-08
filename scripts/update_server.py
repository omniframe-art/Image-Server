import paramiko
import os
import time

# AWS EC2 instance details
#http://YOUR-EC2-HOST.compute.amazonaws.com:5000

#ssh -i /path/to/your-ec2-key.pem your-ssh-user@YOUR_EC2_IP


EC2_HOST = 'YOUR-EC2-HOST.compute.amazonaws.com'
EC2_USER = 'your-ssh-user'
KEY_FILE = '/path/to/your-ec2-key.pem'

LOCAL_DIR = 'test-server'
REMOTE_DIR = '/home/your-ssh-user/'
SERVER_SCRIPT = '/home/your-ssh-user/app.py'
LOG_FILE = '/home/your-ssh-user/server.log'

def upload_files(ssh):
    sftp = ssh.open_sftp()

    for root, dirs, files in os.walk(LOCAL_DIR):
        for dir_name in dirs:
            local_dir_path = os.path.join(root, dir_name)
            relative_dir_path = os.path.relpath(local_dir_path, LOCAL_DIR)
            remote_dir_path = os.path.join(REMOTE_DIR, relative_dir_path)

            try:
                sftp.mkdir(remote_dir_path)
                print(f"Directory created: {remote_dir_path}")
            except IOError:
                print(f"Directory already exists: {remote_dir_path}")
        
        for file in files:
            local_path = os.path.join(root, file)
            relative_path = os.path.relpath(local_path, LOCAL_DIR)
            remote_path = os.path.join(REMOTE_DIR, relative_path)
            
            print(f"Uploading {local_path} to {remote_path}")
            sftp.put(local_path, remote_path)

    sftp.close()

def restart_server(ssh):
    ssh.exec_command("pkill -f 'python3 app.py'")
    time.sleep(1)  
    
    command = "nohup python3 -u app.py > server.log 2>&1 &"    
    ssh.exec_command(command)
    
    print("Server restarted")


def print_logs(ssh):
    # Use journalctl to capture all Python-related logs and our server logs
    command = f"tail -f {LOG_FILE} & journalctl -f | grep python"
    stdin, stdout, stderr = ssh.exec_command(command)

    print("Printing all Python and server logs (Ctrl+C to exit):\n")
    try:
        for line in iter(stdout.readline, ""):
            print(line, end="")
    except KeyboardInterrupt:
        print("\nStopped printing logs")
        # Kill the background tail process
        ssh.exec_command("pkill -f 'tail -f'")

def main():
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    try:
        ssh.connect(EC2_HOST, username=EC2_USER, key_filename=KEY_FILE)
        print("Connected to EC2")

        upload_files(ssh)
        restart_server(ssh)
        print_logs(ssh)

    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        ssh.close()

if __name__ == "__main__":
    main()
