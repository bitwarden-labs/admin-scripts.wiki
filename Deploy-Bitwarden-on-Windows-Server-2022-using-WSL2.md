# Overview

This guide details deploying Bitwarden on Windows Server 2022 with Windows Subsystem for Linux 2 (WSL2). It includes provisioning a virtual machine on Azure, setting up WSL2, and installing Docker and Bitwarden.

# Prerequisites

- Provisioned Windows Server 2022.

# Steps

## Step 1/5: Enabling WSL2 and Setting up Ubuntu

First, enable WSL2 and Virtual Machine Platform on Windows Server 2022. Open PowerShell as Administrator and execute:

```ps1
Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Windows-Subsystem-Linux
Enable-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform
```

> **Please note**: a reboot is needed after each execution.

Now update WSL2:

```bash
wsl --update
```

Its output should be something like: 

```
Downloading: Windows Subsystem for Linux
Installing: Windows Subsystem for Linux
Windows Subsystem for Linux has been installed.
```

## Step 2/5: Install Ubuntu 22.04 LTS on WSL2.

Still in PowerShell, install Ubuntu:

```powershell
wsl --install -d Ubuntu-22.04
```

Upon first launch, set the username as `bitwarden` and choose a strong password:

![image-2](https://github.com/bitwarden-labs/admin-scripts/assets/21882/34b71e2e-11ce-404f-a823-f96eb3f9a684)

## Step 3/5: Configuring Networking and Firewall

Set up networking and firewall configurations to allow traffic to Bitwarden

1. Get IP in Ubuntu: `ip show addr eth0`
2. Get IP and IPv6 in Windows: `ipconfig /all`

**Example:**
| Name | Value |
| --- | --- |
| Windows IP Address | 10.0.0.4 | 
| Windows IPv6 Address | fe80::10c0:3a2c:c7e:65c8%6 | 
| Ubuntu IP |  172.23.129.99 | 


```bash
# Setup port forwarding for HTTP and HTTPS
netsh interface portproxy set v4tov4 listenport=80 listenaddress=10.0.0.4 connectport=80 connectaddress=172.23.129.99
netsh interface portproxy set v4tov4 listenport=443 listenaddress=10.0.0.4 connectport=443 connectaddress=172.23.129.99

# Setup IPv6 to IPv4 forwarding (if applicable)
netsh interface portproxy set v6tov4 listenport=80 listenaddress=fe80::10c0:3a2c:c7e:65c8%6 connectport=80 connectaddress=172.23.129.99
netsh interface portproxy set v6tov4 listenport=443 listenaddress=fe80::10c0:3a2c:c7e:65c8%6 connectport=443 connectaddress=172.23.129.99

# Display current portproxy settings
netsh interface portproxy show all
```

Output:

```
Listen on ipv4:             Connect to ipv4:

Address         Port        Address         Port
--------------- ----------  --------------- ----------
10.0.0.4        80          172.23.129.99   80
10.0.0.4        443         172.23.129.99   443

Listen on ipv6:             Connect to ipv4:

Address         Port        Address         Port
--------------- ----------  --------------- ----------
fe80::10c0:3a2c:c7e:65c8%6 80          172.23.129.99   80
fe80::10c0:3a2c:c7e:65c8%6 443         172.23.129.99   443
```

![image-3](https://github.com/bitwarden-labs/admin-scripts/assets/21882/70ae8177-3c6c-4ed0-994f-525caf28b951)

## Step 4/5: Installing Docker in Ubuntu on WSL2

Add Docker’s official GPG key and set up the repository, then install Docker packages:

```bash
# Update and upgrade Ubuntu packages:
sudo apt-get update && sudo apt-get upgrade -y

# Remove any existing Docker packages that might conflict:
for pkg in docker.io docker-doc docker-compose docker-compose-v2 podman-docker containerd runc; do sudo apt-get remove $pkg; done

# Add Docker’s official GPG key and set up the repository, then install Docker packages

sudo apt-get update && sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
```

Add the `bitwarden` user to the Docker group:

```bash
sudo groupadd docker
sudo usermod -aG docker bitwarden
newgrp docker
```

Try:

```bash
docker run hello-world
```

## Step 5/5: Installing Bitwarden on WSL2

This [article](https://bitwarden.com/help/install-on-premise-linux/) will walk you through the procedure to install and deploy Bitwarden to your own Linux server acknowledging the `bitwarden` user has been added to the docker group already:

```bash
sudo mkdir /opt/bitwarden
sudo chmod -R 700 /opt/bitwarden
sudo chown -R bitwarden:bitwarden /opt/bitwarden

# Download the Bitwarden installation script (bitwarden.sh) to your machine:
curl -Lso bitwarden.sh "https://func.bitwarden.com/api/dl/?app=self-host&platform=linux" && chmod 700 bitwarden.sh
./bitwarden.sh install
```

Follow the steps on the screen and continue with the [Post-install configuration](https://bitwarden.com/help/install-on-premise-linux/#post-install-configuration).

# Migration from Docker Desktop to WSL

Ensure that Bitwarden is installed and operational before proceeding to data migration, also install Bitwarden on WSL as per this guide:

```bash
./bitwarden.sh stop
```

Navigate to the Docker Desktop data directory where bwdata is located. This will typically be in a path similar to:

```ps1
C:\Users\<Your-Username>\bwdata\
```

Within this directory, you'll find several subdirectories `core`, `env`, `mssql`, `identity`c that contain all necessary Bitwarden data.

Open your WSL terminal and create a backup of the existing WSL `bwdata` directory for safety:

```bash
mv ~/bwdata ~/bwdata_backup
```

Copy the Docker Desktop bwdata folders to your WSL environment. You can do this by first mounting your C drive in WSL if not already mounted:


```bash
sudo mkdir /mnt/c
sudo mount -t drvfs C: /mnt/c
```

Now use cp to copy Docker Desktop data to the Bitwarden directory in WSL:

```bash
cp -R /mnt/c/Users/<Your-Username>/bwdata/core ~/bwdata/core
cp -R /mnt/c/Users/<Your-Username>/bwdata/env ~/bwdata/env
cp -R /mnt/c/Users/<Your-Username>/bwdata/mssql ~/bwdata/mssql
cp -R /mnt/c/Users/<Your-Username>/bwdata/identity ~/bwdata/identity
```

After the data has been successfully copied, restart Bitwarden to load the new data:

```bash
./bitwarden.sh start
```

Verify that all services are running correctly and that your previous configurations and data are intact.