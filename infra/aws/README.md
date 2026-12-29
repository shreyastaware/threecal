# threecal on AWS (EC2 + RDS Postgres)

Production backend in `ap-south-1` (Mumbai), stack `threecal-production`, defined in [`threecal.yaml`](threecal.yaml).

```
Internet ──▶ Elastic IP ──▶ EC2 t4g.small (Amazon Linux 2023, Docker)
                              ├─ threecal-caddy  :80/:443  automatic Let's Encrypt TLS for api.threecal.com
                              └─ threecal-api    :8000     FastAPI image from ECR (not exposed)
                                        │
                                        ▼
                              RDS Postgres 17 db.t4g.micro (private subnets, encrypted, 7-day PITR)
```

- **Config:** app settings live in SSM Parameter Store under `/threecal/production/` (SecureString). The instance turns them into `/opt/threecal/api.env` on every deploy and builds `DATABASE_URL` from the RDS secret in Secrets Manager.
- **Deploys:** `/usr/local/bin/threecal-deploy <tag>` on the instance pulls the image, runs `alembic upgrade head` in a one-off container, swaps the API container (a few seconds of downtime), waits for `/health` and starts Caddy if needed.
- **Access:** no SSH and no open ports besides 80/443. Use SSM Session Manager.
- **One instance only:** the in-process job scheduler (`SCHEDULER_ENABLED=true`) must not run twice.
- **Cost:** roughly $25/month (EC2 t4g.small, RDS db.t4g.micro + 20 GB gp3, Elastic IP, Secrets Manager, ECR).

## Day-to-day

```bash
export AWS_PROFILE=threecal AWS_REGION=ap-south-1

# Deploy the current checkout (builds arm64 locally, pushes to ECR, rolls out via SSM)
infra/aws/scripts/deploy.sh

# Change settings: edit a local env file (never commit it), load it, then redeploy to apply
infra/aws/scripts/put-params.sh production ~/threecal-production.env
infra/aws/scripts/deploy.sh

# Shell on the instance / API logs
aws ssm start-session --target "$(aws cloudformation describe-stacks --stack-name threecal-production \
  --query "Stacks[0].Outputs[?OutputKey=='InstanceId'].OutputValue" --output text)"
sudo docker logs -f threecal-api        # inside the session
sudo docker logs -f threecal-caddy      # TLS / certificate issues
```

`aws ssm start-session` needs the [Session Manager plugin](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-install-plugin.html).

Pushes to `main` deploy automatically: `.github/workflows/deploy-backend.yml` runs after CI succeeds when `backend/` or `infra/aws/` changed since the last deploy, assuming `DeployRoleArn` through GitHub OIDC (no stored AWS keys). Only CI runs for pushes to this repository's `main` qualify (fork pull requests are rejected), and the deploy job runs in the `aws-production` GitHub environment (deployments limited to `main`), which the role's trust policy requires. Repository variables it needs: `AWS_REGION=ap-south-1`, `AWS_STACK_NAME=threecal-production`, `AWS_DEPLOY_ROLE_ARN=<DeployRoleArn output>`.

## Settings

[`production.env.example`](production.env.example) lists what to load with `put-params.sh`. Already set in SSM: `JWT_SECRET_KEY`, `CREDENTIALS_ENCRYPTION_KEY`, `WEBHOOK_SECRET` (generated; never change `CREDENTIALS_ENCRYPTION_KEY`, it decrypts stored provider credentials), `FRONTEND_URL`, `CORS_ORIGINS`, `EMAIL_PROVIDER=loops`, `SMTP_FROM_EMAIL`, `LOG_LEVEL`.

Set by the instance and not needed in SSM: `ENVIRONMENT=production`, `AUTO_CREATE_TABLES=false`, `SCHEDULER_ENABLED=true`, `TRUST_PROXY_HEADERS=true`, `AUTH_COOKIE_SECURE=true`, `PUBLIC_API_URL=https://<ApiDomain>`, `DATABASE_URL`. An SSM value with the same name overrides the first six.

## Infrastructure changes

```bash
aws cloudformation deploy --stack-name threecal-production --template-file infra/aws/threecal.yaml \
  --capabilities CAPABILITY_IAM --no-execute-changeset    # review the change set, then execute it
```

- Changing the instance user data, AMI or instance type replaces the instance. The Elastic IP and everything in RDS are kept; the new instance boots the `latest` image and Caddy fetches a new certificate.
- Validate first: `uvx --from cfn-lint cfn-lint infra/aws/threecal.yaml`.

## Backups and restore

RDS takes daily snapshots (02:00 IST) and keeps 7 days of point-in-time recovery. Restore with *RDS → Automated backups → Restore to point in time* into a new instance, then point the stack at it or copy the data back. The app's SQLite-to-R2 backup job skips Postgres. Deleting the stack keeps a final snapshot and the DB secret; `DeletionProtection` must be turned off on the database first.
