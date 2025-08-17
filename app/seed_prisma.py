from __future__ import annotations

from passlib.context import CryptContext
from .prisma_client import prisma

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


async def seed_static() -> None:
    # Teams
    general_team = await prisma.teams.upsert(
        where={"name": "General"},
        data={
            "create": {"name": "General"},
            "update": {},
        },
    )
    
    # Test Users with Authentication
    password_hash = get_password_hash("demo123")
    
    creator_user = await prisma.users.upsert(
        where={"email": "creator@presidio.com"},
        data={
            "create": {
                "email": "creator@presidio.com",
                "name": "Sarah Chen",
                "password_hash": password_hash,
            },
            "update": {
                "name": "Sarah Chen",
                "password_hash": password_hash,
            },
        },
    )
    
    consumer_user = await prisma.users.upsert(
        where={"email": "consumer@presidio.com"},
        data={
            "create": {
                "email": "consumer@presidio.com",
                "name": "Marcus Johnson",
                "password_hash": password_hash,
            },
            "update": {
                "name": "Marcus Johnson",
                "password_hash": password_hash,
            },
        },
    )
    
    # Add users to General team
    await prisma.team_memberships.upsert(
        where={"user_id_team_id": {"user_id": creator_user.id, "team_id": general_team.id}},
        data={
            "create": {"user_id": creator_user.id, "team_id": general_team.id, "role": "member"},
            "update": {},
        },
    )
    await prisma.team_memberships.upsert(
        where={"user_id_team_id": {"user_id": consumer_user.id, "team_id": general_team.id}},
        data={
            "create": {"user_id": consumer_user.id, "team_id": general_team.id, "role": "member"},
            "update": {},
        },
    )
    
    # Updated Domains/Categories
    domains = []
    for key, name in [
        ("app-dev", "App-Dev"), 
        ("devops", "DevOps"), 
        ("management", "Management"), 
        ("hr", "HR"), 
        ("finance", "Finance"), 
        ("admin", "Admin")
    ]:
        domain = await prisma.domains.upsert(
            where={"key": key},
            data={
                "create": {"key": key, "name": name},
                "update": {"name": name},
            },
        )
        domains.append(domain)
    
    # Updated Tags
    tags = []
    for key, name in [
        ("code-generation", "Code Generation"),
        ("deployment", "Deployment"), 
        ("planning", "Planning"),
        ("communication", "Communication"),
        ("analysis", "Analysis"),
        ("documentation", "Documentation"),
        ("automation", "Automation"),
        ("review", "Review"),
        ("testing", "Testing"),
        ("optimization", "Optimization")
    ]:
        tag = await prisma.tags.upsert(
            where={"key": key},
            data={
                "create": {"key": key, "name": name},
                "update": {"name": name},
            },
        )
        tags.append(tag)
    
    # Sample Prompts
    sample_prompts = [
        {
            "title": "React Component Generator",
            "description": "Generate a React functional component with TypeScript, props interface, and basic styling",
            "content": "Create a React functional component called {{componentName}} that:\n1. Uses TypeScript with proper prop types\n2. Includes basic CSS modules for styling\n3. Has proper JSDoc comments\n4. Follows React best practices\n5. Includes proper error handling\n\nProps should include: {{propsList}}\nMain functionality: {{functionality}}",
            "author_id": creator_user.id,
            "visibility_mode": "ORG",
            "domain_key": "app-dev",
            "tag_keys": ["code-generation", "documentation"],
            "use_count": 15,
            "avg_rating": 4.5,
            "rating_count": 6
        },
        {
            "title": "Docker Deployment Script",
            "description": "Automated Docker deployment script with health checks and rollback capabilities",
            "content": "Create a deployment script that:\n1. Builds Docker image for {{serviceName}}\n2. Runs health checks on {{healthEndpoint}}\n3. Implements blue-green deployment\n4. Includes rollback mechanism if health checks fail\n5. Sends deployment notifications to {{notificationChannel}}\n\nEnvironment: {{environment}}\nRegistry: {{dockerRegistry}}\nNamespace: {{kubernetesNamespace}}",
            "author_id": creator_user.id,
            "visibility_mode": "ORG", 
            "domain_key": "devops",
            "tag_keys": ["deployment", "automation"],
            "use_count": 23,
            "avg_rating": 4.8,
            "rating_count": 10
        },
        {
            "title": "Sprint Planning Template",
            "description": "Comprehensive sprint planning agenda and facilitation guide",
            "content": "Sprint Planning Agenda for {{teamName}}:\n\n1. **Sprint Goal Definition** (15 mins)\n   - Review product roadmap priorities\n   - Define clear, measurable sprint goal\n\n2. **Capacity Planning** (10 mins)\n   - Team availability: {{teamCapacity}}\n   - Account for holidays/PTO: {{timeOff}}\n\n3. **Backlog Refinement** (30 mins)\n   - Story estimation for {{storyCount}} items\n   - Acceptance criteria review\n   - Dependencies identification\n\n4. **Sprint Commitment** (15 mins)\n   - Finalize sprint backlog\n   - Risk assessment\n   - Definition of Done confirmation",
            "author_id": creator_user.id,
            "visibility_mode": "ORG",
            "domain_key": "management", 
            "tag_keys": ["planning", "communication"],
            "use_count": 31,
            "avg_rating": 4.2,
            "rating_count": 8
        },
        {
            "title": "Employee Onboarding Checklist",
            "description": "Complete new hire onboarding process with timeline and responsibilities",
            "content": "New Employee Onboarding for {{employeeName}} - {{position}}\n\n**Week 1: Setup & Orientation**\n- [ ] Workspace setup and equipment delivery\n- [ ] IT accounts creation: {{systemsList}}\n- [ ] Welcome email with first day agenda\n- [ ] Manager introduction meeting\n- [ ] Team introduction session\n- [ ] Company culture overview\n\n**Week 2-4: Role-Specific Training**\n- [ ] Department overview with {{departmentHead}}\n- [ ] Role-specific training modules\n- [ ] Buddy assignment: {{buddyName}}\n- [ ] Initial project assignment\n- [ ] 30-day goal setting\n\n**Month 2-3: Integration**\n- [ ] Performance check-in meetings\n- [ ] Feedback collection\n- [ ] 90-day review preparation",
            "author_id": consumer_user.id,
            "visibility_mode": "ORG",
            "domain_key": "hr",
            "tag_keys": ["planning", "documentation"],
            "use_count": 18,
            "avg_rating": 4.6,
            "rating_count": 5
        },
        {
            "title": "Budget Analysis Report",
            "description": "Monthly budget variance analysis template with key metrics and insights",
            "content": "Monthly Budget Analysis for {{department}} - {{monthYear}}\n\n**Executive Summary**\n- Budget: ${{budgetAmount}}\n- Actual: ${{actualAmount}}\n- Variance: {{variancePercentage}}%\n- Status: {{statusIndicator}}\n\n**Key Metrics**\n1. **Revenue Performance**\n   - Target: ${{revenueTarget}}\n   - Actual: ${{revenueActual}}\n   - Growth: {{growthRate}}%\n\n2. **Expense Categories**\n   - Personnel: {{personnelCosts}} ({{personnelPercent}}%)\n   - Operations: {{operationalCosts}} ({{operationalPercent}}%)\n   - Technology: {{techCosts}} ({{techPercent}}%)\n\n3. **Recommendations**\n   - {{recommendation1}}\n   - {{recommendation2}}\n   - {{actionItems}}",
            "author_id": consumer_user.id,
            "visibility_mode": "ORG",
            "domain_key": "finance",
            "tag_keys": ["analysis", "documentation"],
            "use_count": 12,
            "avg_rating": 4.3,
            "rating_count": 4
        }
    ]
    
    # Create sample prompts with relationships
    for prompt_data in sample_prompts:
        # Find domain
        domain = next(d for d in domains if d.key == prompt_data["domain_key"])
        
        # Check if prompt already exists
        existing_prompt = await prisma.prompts.find_first(
            where={"title": prompt_data["title"], "author_id": prompt_data["author_id"]}
        )
        
        if existing_prompt:
            # Update existing prompt
            prompt = await prisma.prompts.update(
                where={"id": existing_prompt.id},
                data={
                    "description": prompt_data["description"],
                    "content": prompt_data["content"],
                    "use_count": prompt_data["use_count"],
                    "avg_rating": prompt_data["avg_rating"],
                    "rating_count": prompt_data["rating_count"],
                },
            )
        else:
            # Create new prompt
            prompt = await prisma.prompts.create(data={
                "title": prompt_data["title"],
                "description": prompt_data["description"],
                "content": prompt_data["content"],
                "author_id": prompt_data["author_id"],
                "visibility_mode": prompt_data["visibility_mode"],
                "use_count": prompt_data["use_count"],
                "avg_rating": prompt_data["avg_rating"],
                "rating_count": prompt_data["rating_count"],
            })
        
        # Add domain classification
        await prisma.prompt_domain_assignments.upsert(
            where={"prompt_id_domain_id": {"prompt_id": prompt.id, "domain_id": domain.id}},
            data={
                "create": {"prompt_id": prompt.id, "domain_id": domain.id},
                "update": {},
            },
        )
        
        # Add tags
        for tag_key in prompt_data["tag_keys"]:
            tag = next(t for t in tags if t.key == tag_key)
            await prisma.prompt_tags.upsert(
                where={"prompt_id_tag_id": {"prompt_id": prompt.id, "tag_id": tag.id}},
                data={
                    "create": {"prompt_id": prompt.id, "tag_id": tag.id},
                    "update": {},
                },
            )
        
        # Add some ratings (simulate consumer rating creator's prompts)
        if prompt_data["author_id"] == creator_user.id:
            await prisma.ratings.upsert(
                where={"prompt_id_user_id": {"prompt_id": prompt.id, "user_id": consumer_user.id}},
                data={
                    "create": {"prompt_id": prompt.id, "user_id": consumer_user.id, "stars": 5},
                    "update": {"stars": 5},
                },
            )


